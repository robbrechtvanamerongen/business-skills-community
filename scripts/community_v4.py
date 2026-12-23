"""Public-only Community distribution validator and download/install checks."""
import argparse
import hashlib
import io
import json
import re
import subprocess
import sys
import unicodedata
import zipfile
from pathlib import Path

LICENSE_SHA = "ea310ff98930b7945e5936b4d1cb210d8266139023e25371e4c88b185ec6180a"
REPO = "robbrechtvanamerongen/business-skills-community"
MAX_FILE = 256 * 1024
MAX_MEMBER = 64 * 1024
MAX_SKILLS = 12
MAX_MEMBERS = 32
POLICY = ".github/publication-allowlist.json"
RECEIPT = "dist/SHA256SUMS"
HEX = re.compile(r"[0-9a-f]{64}\Z")
COMMIT = re.compile(r"[0-9a-f]{40}\Z")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
VERSION = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\Z")
PATH = re.compile(r"(?:[a-zA-Z0-9._-]+/)*[a-zA-Z0-9._-]+\Z")
SECRET_PATTERNS = (
    re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{40,}"),
    re.compile(r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----"),
    re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{20,}"),
)
PRIVATE_REFS = re.compile(r"(?:file://|/workspace/|/mnt/data/)", re.I)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, "Duplicate JSON key")
        result[key] = value
    return result


def read_json(raw):
    return json.loads(raw, object_pairs_hook=pairs)


def json_bytes(data):
    return (json.dumps(data, indent=2, sort_keys=True, ensure_ascii=True) + "\n").encode()


def match(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def safe_path(path):
    return match(PATH, path) and not any(p in (".", "..") for p in path.split("/"))


def scan(raw):
    require(len(raw) <= MAX_MEMBER, "Oversized text member")
    try:
        text = raw.decode("utf-8")
    except UnicodeError:
        raise ValueError("Non-UTF-8 member") from None
    require(not any(unicodedata.category(c) in {"Cc", "Cf"} and c not in "\n\r\t" for c in text), "Hidden/control character")
    require(not any(p.search(text) for p in SECRET_PATTERNS), "Possible credential; investigate privately")
    require(not PRIVATE_REFS.search(text), "Private repository or local path; investigate privately")
    return text


def validate_member_map(files):
    require(isinstance(files, dict) and 1 <= len(files) <= MAX_MEMBERS, "Invalid file inventory")
    require("SKILL.md" in files, "Missing SKILL.md")
    for path, sha in files.items():
        require(path in {"SKILL.md", "agents/openai.yaml"} or (
            safe_path(path) and re.fullmatch(r"(?:references|templates)/[a-z0-9][a-z0-9._-]*\.md", path)
        ), "Unapproved member path/type")
        require(match(HEX, sha), "Invalid member digest")


def validate_skill(slug, files):
    for path, raw in files.items():
        text = scan(raw)
        if path == "SKILL.md":
            require(re.match(r"\A---\nname: " + re.escape(slug) + r"\ndescription: [^\n]+\n---\n\s*\S", text) is not None,
                    "Invalid dependency-free skill frontmatter")
        if path == "agents/openai.yaml":
            require(re.fullmatch(r'interface:\n  display_name: "[^"\n]+"\n  short_description: "[^"\n]+"\n', text) is not None,
                    "Invalid UI metadata")


def canonical_zip(files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, raw in sorted(files.items()):
            info = zipfile.ZipInfo(name, date_time=(2026, 11, 27, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, raw)
    return out.getvalue()


def inventory(skills, version):
    require(match(VERSION, version) and len(version) <= 24, "Invalid release version")
    require(isinstance(skills, dict) and 1 <= len(skills) <= MAX_SKILLS, "Invalid skill registry")
    apm = {"plugin.json", "apm.lock.yaml"}
    native = set()
    layouts = {}
    for slug, spec in sorted(skills.items()):
        require(match(SLUG, slug) and len(slug) <= 64, "Invalid skill identifier")
        require(isinstance(spec, dict) and set(spec) == {"version", "files"} and match(VERSION, spec["version"]) and len(spec["version"]) <= 24, "Invalid skill version or fields")
        validate_member_map(spec["files"])
        members = set(spec["files"]) | {"LICENSE.md"}
        apm |= {"skills/" + slug + "/" + p for p in members}
        native |= {slug + "/" + p for p in members}
        layouts[f"dist/{slug}-m365-copilot-{version}.zip"] = members - {"agents/openai.yaml"}
    layouts[f"dist/business-skills-community-{version}.zip"] = apm
    layouts["dist/skill.zip"] = native
    return layouts


def apm_lock(files):
    prefix = "lockfile_version: '1'\ndependencies: []\npack:\n  format: claude-plugin\n  target: all\n  bundle_files:\n"
    return (prefix + "".join(f"    {p}: {digest(raw)}\n" for p, raw in sorted(files.items()) if p != "apm.lock.yaml")).encode("ascii")


def manifest(version):
    return json_bytes({"name": "business-skills-community", "version": version,
                       "description": "Reviewed public Community agent skills.",
                       "author": {"name": "robbrechtvanamerongen"}})


def checksum_receipt(archives):
    return "".join(f"{spec['sha256']}  {Path(path).name}\n" for path, spec in sorted(archives.items())).encode("ascii")


def open_archive(raw, spec, layout):
    require(len(raw) <= MAX_FILE and digest(raw) == spec["sha256"], "Archive size or digest mismatch")
    require(isinstance(spec["members"], dict) and set(spec["members"]) == layout, "Unexpected member allowlist")
    files = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        require(not archive.comment and archive.namelist() == sorted(layout), "Unexpected or duplicate archive member")
        for info in archive.infolist():
            require(info.orig_filename == info.filename and not info.is_dir() and info.create_system == 3
                    and info.external_attr == 0o100644 << 16 and info.compress_type == zipfile.ZIP_STORED
                    and not info.flag_bits and not info.extra and not info.comment
                    and info.file_size <= MAX_MEMBER and info.compress_size == info.file_size, "Unsafe ZIP metadata")
            content = archive.read(info)
            require(digest(content) == spec["members"][info.filename], "Member digest mismatch")
            scan(content)
            files[info.filename] = content
    require(canonical_zip(files) == raw, "Noncanonical or hidden ZIP bytes")
    return files


def verify_payload(entries):
    """Validate exact payload inventory (no infrastructure; check that separately)."""
    license_raw = entries["LICENSE.md"]
    require(digest(license_raw) == LICENSE_SHA, "License mismatch")
    require(len(entries[POLICY]) <= MAX_FILE, "Oversized policy")
    policy = read_json(entries[POLICY])
    require(isinstance(policy, dict) and set(policy) == {"schema", "version", "license_sha256", "skills", "archives"}
            and type(policy["schema"]) is int and policy["schema"] == 4 and policy["license_sha256"] == LICENSE_SHA, "Invalid policy")
    version, skills = policy["version"], policy["skills"]
    require(version != "0.1.0", "Legacy release must use legacy policy")
    layouts = inventory(skills, version)
    archives = policy["archives"]
    require(isinstance(archives, dict) and set(archives) == set(layouts), "Unexpected archive inventory")
    require(set(entries) == set(layouts) | {"LICENSE.md", POLICY, RECEIPT}, "Unexpected or missing payload")
    unpacked = {}
    for path, layout in layouts.items():
        spec = archives[path]
        require(isinstance(spec, dict) and set(spec) == {"sha256", "members"}, "Invalid archive record")
        unpacked[path] = open_archive(entries[path], spec, layout)
    require(entries[RECEIPT] == checksum_receipt(archives), "Checksum receipt mismatch")
    bundle = unpacked[f"dist/business-skills-community-{version}.zip"]
    require(bundle["plugin.json"] == manifest(version) and bundle["apm.lock.yaml"] == apm_lock(bundle), "Invalid APM identity or dependency lock")
    for slug, spec in sorted(skills.items()):
        expected = {p: bundle[f"skills/{slug}/{p}"] for p in spec["files"]}
        require(all(digest(raw) == spec["files"][p] for p, raw in expected.items()), "Skill digest mismatch")
        validate_skill(slug, expected)
        expected["LICENSE.md"] = license_raw
        for p, raw in expected.items():
            require(bundle[f"skills/{slug}/{p}"] == raw and unpacked["dist/skill.zip"][f"{slug}/{p}"] == raw, "APM/native payload mismatch")
            if p != "agents/openai.yaml":
                require(unpacked[f"dist/{slug}-m365-copilot-{version}.zip"][p] == raw, "M365 payload mismatch")
    return policy



def validate_snapshot(entries, infrastructure):
    try:
        require(all(mode == "100644" and len(raw) <= MAX_FILE for mode, raw in entries.values()), "Unsupported tracked mode or size")
        require(set(infrastructure) <= set(entries), "Missing infrastructure")
        payload = {p: raw for p, (_, raw) in entries.items() if p not in set(infrastructure) - {"LICENSE.md", POLICY}}
        verify_payload(payload)
        return []
    except (ValueError, KeyError, TypeError, OSError, zipfile.BadZipFile, RuntimeError, NotImplementedError, OverflowError):
        return ["Community v4 payload or tracked inventory invalid; inspect privately."]


def archive_paths(root):
    policy = read_json((root / POLICY).read_bytes())
    if policy["schema"] == 4:
        return sorted(inventory(policy["skills"], policy["version"]))
    if policy["schema"] == 3:
        return ["dist/business-skills-community-0.1.0.zip",
                "dist/hello-world-m365-copilot-0.1.0.zip", "dist/skill.zip"]
    raise ValueError("Unsupported policy")


def anonymous_download(root, commit, version, destination):
    import os
    require(match(COMMIT, commit), "Invalid exact commit")
    require(version is None or match(VERSION, version), "Invalid release version")
    destination.mkdir(mode=0o700, exist_ok=False)
    home = destination / "home"
    home.mkdir()
    for path in [*archive_paths(root), RECEIPT, "LICENSE.md"]:
        if version:
            url = f"https://github.com/{REPO}/releases/download/v{version}/{Path(path).name}"
        else:
            url = f"https://raw.githubusercontent.com/{REPO}/{commit}/{path}"
        target = destination / path
        target.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["curl", "-q", "--fail", "--silent", "--show-error", "--location",
                        "--proto", "=https", "--proto-redir", "=https", "--tlsv1.2",
                        "--retry", "3", "--max-time", "60", "--max-filesize", str(MAX_FILE),
                        "-o", str(target), url], check=True,
                       env={"PATH": os.environ["PATH"], "HOME": str(home)})
        require(target.read_bytes() == (root / path).read_bytes(), "Anonymous download mismatch")
    print("PASS all anonymous distribution files")


def install_all(root, downloaded, binary):
    import os
    import tempfile
    paths = archive_paths(root)
    bundle_path = next(p for p in paths if p.startswith("dist/business-skills-community-"))
    bundle = downloaded / bundle_path
    require(bundle.read_bytes() == (root / bundle_path).read_bytes(), "Unexpected bundle bytes")
    with zipfile.ZipFile(bundle) as archive:
        expected = {p[len("skills/"):]: archive.read(p) for p in archive.namelist()
                    if p.startswith("skills/") and not p.endswith("/agents/openai.yaml")}
    require(bool(expected), "Missing skills")
    skills = sorted({p.split("/")[0] for p in expected})
    for target, native in (("claude", ".claude"), ("copilot", ".github"), ("codex", ".codex")):
        with tempfile.TemporaryDirectory() as tmp:
            sandbox = Path(tmp)
            home, project = sandbox / "home", sandbox / "project"
            home.mkdir()
            project.mkdir()
            env = {"PATH": os.environ["PATH"], "HOME": str(home), "USERPROFILE": str(home),
                   "APM_HOME": str(home / ".apm"), "XDG_CONFIG_HOME": str(home / ".config"),
                   "XDG_CACHE_HOME": str(home / ".cache"), "CI": "true", "GIT_CONFIG_NOSYSTEM": "1",
                   "GIT_TERMINAL_PROMPT": "0"}
            subprocess.run(["git", "init", "-q"], cwd=project, env=env, check=True)
            subprocess.run([str(binary.resolve()), "install", str(bundle.resolve()), "--target", target],
                           cwd=project, env=env, check=True, stdout=subprocess.DEVNULL)
            require((project / "apm.lock.yaml").is_file(), "Missing installed lockfile")
            for skill in skills:
                found = False
                for directory in (".agents", native):
                    base = project / directory / "skills"
                    if (base / skill / "SKILL.md").is_file():
                        found = True
                        for path, data in expected.items():
                            if path.startswith(skill + "/"):
                                installed = base / path
                                require(installed.is_file() and installed.read_bytes() == data, "Installed skill bytes differ")
                require(found, "Skill missing after install")
        print(f"PASS APM installation: {target}; {len(skills)} skills")


def cli():
    parser = argparse.ArgumentParser(description="Public distribution verification (read-only)")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    sub = parser.add_subparsers(dest="command", required=True)
    download = sub.add_parser("download")
    download.add_argument("--commit", required=True)
    download.add_argument("--release-version")
    download.add_argument("--destination", type=Path, required=True)
    install = sub.add_parser("install")
    install.add_argument("--downloaded", type=Path, required=True)
    install.add_argument("--apm-bin", type=Path, required=True)
    args = parser.parse_args()
    try:
        from validate_community import validate, staged_entries
        require(not validate(staged_entries(args.root)), "Tracked snapshot validation failed")
        if args.command == "download":
            anonymous_download(args.root, args.commit, args.release_version, args.destination)
        else:
            install_all(args.root, args.downloaded, args.apm_bin)
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError, zipfile.BadZipFile, RuntimeError):
        print("Distribution verification failed closed.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(cli())
