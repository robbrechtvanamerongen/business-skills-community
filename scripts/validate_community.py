"""Validate tracked public distribution bytes; never extract or print payloads."""
import hashlib
import io
import json
import re
import subprocess
import sys
import unicodedata
import zipfile
from pathlib import Path

POLICY = '.github/publication-allowlist.json'
RECEIPT = 'dist/SHA256SUMS'
LICENSE = 'LICENSE.md'
INFRA = frozenset({
    'README.md', 'SECURITY.md', LICENSE, '.github/CODEOWNERS', POLICY,
    '.github/workflows/community-validation.yml', 'docs/publication-process.md',
    'scripts/validate_community.py', 'scripts/verify_apm_release.py', 'tests/test_validate_community.py',
    'scripts/community_v4.py', 'tests/test_community_v4.py',
})
APM = 'dist/business-skills-community-0.1.0.zip'
M365 = 'dist/hello-world-m365-copilot-0.1.0.zip'
NATIVE = 'dist/skill.zip'
SKILL = 'skills/hello-world/SKILL.md'
UI = 'skills/hello-world/agents/openai.yaml'
LICENSE_MEMBERS = {
    APM: 'skills/hello-world/LICENSE.md',
    M365: 'LICENSE.md',
    NATIVE: 'hello-world/LICENSE.md',
}
LAYOUTS = {
    APM: {'apm.lock.yaml', 'plugin.json', SKILL, UI, LICENSE_MEMBERS[APM]},
    M365: {'SKILL.md', LICENSE_MEMBERS[M365]},
    NATIVE: {'hello-world/SKILL.md', 'hello-world/agents/openai.yaml', LICENSE_MEMBERS[NATIVE]},
}
MAX_FILE = 256 * 1024
MAX_MEMBER = 64 * 1024
SECRET_PATTERNS = (
    re.compile(r'gh[pousr]_[A-Za-z0-9]{30,}'),
    re.compile(r'github_pat_[A-Za-z0-9_]{40,}'),
    re.compile(r'-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----'),
    re.compile(r'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b'),
    re.compile(r'\bxox[baprs]-[A-Za-z0-9-]{10,}'),
)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate key')
        result[key] = value
    return result


def scan_text(raw, errors):
    try:
        text = raw.decode('utf-8')
    except UnicodeError:
        errors.append('Non-UTF-8 content is forbidden.')
        return ''
    if any(unicodedata.category(c) in {'Cc', 'Cf'} and c not in '\n\r\t' for c in text):
        errors.append('Hidden/control characters are forbidden.')
    if any(p.search(text) for p in SECRET_PATTERNS):
        errors.append('Possible credential detected; investigate privately.')
    return text


def approved_policy(raw):
    policy = json.loads(raw, object_pairs_hook=unique_pairs)
    if not isinstance(policy, dict) or set(policy) != {'schema', 'archives', 'license_sha256'} or type(policy['schema']) is not int or policy['schema'] != 3:
        raise ValueError('invalid policy schema')
    license_sha256 = policy['license_sha256']
    if not isinstance(license_sha256, str) or not re.fullmatch(r'[0-9a-f]{64}', license_sha256):
        raise ValueError('invalid license digest')
    archives = policy['archives']
    if not isinstance(archives, dict) or set(archives) != set(LAYOUTS):
        raise ValueError('invalid archive inventory')
    for path, spec in archives.items():
        if not isinstance(spec, dict) or set(spec) != {'sha256', 'members'} or not isinstance(spec['members'], dict) or set(spec['members']) != LAYOUTS[path]:
            raise ValueError('invalid member inventory')
        if any(not isinstance(d, str) or not re.fullmatch(r'[0-9a-f]{64}', d)
               for d in [spec['sha256'], *spec['members'].values()]):
            raise ValueError('invalid digest')
    return archives, license_sha256


def canonical_zip(files):
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_STORED) as archive:
        for name, raw in sorted(files.items()):
            info = zipfile.ZipInfo(name, date_time=(2026, 11, 27, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, raw)
    return output.getvalue()


def inspect_archive(raw, spec, errors):
    if digest(raw) != spec['sha256']:
        errors.append('Archive SHA-256 mismatch.')
    files = {}
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            infos = archive.infolist()
            names = [info.filename for info in infos]
            if names != sorted(spec['members']) or archive.comment:
                raise ValueError('invalid ZIP inventory or comment')
            for info in infos:
                if (info.orig_filename != info.filename or info.is_dir() or info.create_system != 3
                        or info.external_attr != 0o100644 << 16 or info.compress_type != zipfile.ZIP_STORED
                        or info.flag_bits != 0 or info.extra or info.comment
                        or info.file_size > MAX_MEMBER or info.compress_size != info.file_size):
                    raise ValueError('unsupported ZIP metadata')
                content = archive.read(info)
                if digest(content) != spec['members'][info.filename]:
                    errors.append('Archive member SHA-256 mismatch.')
                scan_text(content, errors)
                files[info.filename] = content
        # Reject prefix/trailer data, inconsistent headers, and hidden metadata,
        # even when an updated outer hash appears in the candidate policy.
        if canonical_zip(files) != raw:
            raise ValueError('noncanonical ZIP bytes')
    except (OSError, ValueError, RuntimeError, NotImplementedError, zipfile.BadZipFile, OverflowError):
        errors.append('Invalid or noncanonical ZIP; only reviewed regular text members are permitted.')
        return {}
    return files


def validate_apm(files, errors):
    try:
        manifest = json.loads(files['plugin.json'], object_pairs_hook=unique_pairs)
        if (not isinstance(manifest, dict) or set(manifest) != {'name', 'version', 'description', 'author'}
                or manifest['name'] != 'business-skills-community' or manifest['version'] != '0.1.0'
                or not isinstance(manifest['description'], str) or not manifest['description'].strip()
                or manifest['author'] != {'name': 'robbrechtvanamerongen'}):
            raise ValueError('unsupported manifest')
        lock = "lockfile_version: '1'\ndependencies: []\npack:\n  format: claude-plugin\n  target: all\n  bundle_files:\n"
        for name in sorted(set(files) - {'apm.lock.yaml'}):
            lock += f'    {name}: {digest(files[name])}\n'
        if files['apm.lock.yaml'] != lock.encode('ascii'):
            raise ValueError('invalid bundle lock')
    except (KeyError, ValueError, TypeError, UnicodeError):
        errors.append('Invalid APM identity, dependency-free manifest or bundle lock.')


def validate(entries):
    """Entries map tracked paths to (Git mode, blob bytes). Return safe errors."""
    errors = []
    try:
        # Preserve frozen schema-3 checks; dispatch only exact schema 4.
        if json.loads(entries[POLICY][1], object_pairs_hook=unique_pairs).get("schema") == 4:
            from community_v4 import validate_snapshot
            for path in INFRA:
                if path in entries:
                    scan_text(entries[path][1], errors)
            return errors + validate_snapshot(entries, INFRA)
    except (KeyError, ValueError, TypeError, AttributeError, UnicodeError):
        return ["Invalid or missing publication allowlist."]
    try:
        mode, raw = entries[POLICY]
        if mode != '100644' or len(raw) > MAX_FILE:
            raise ValueError('invalid policy file')
        approved, license_sha256 = approved_policy(raw)
    except (KeyError, ValueError, TypeError, UnicodeError):
        return ['Invalid or missing publication allowlist.']
    if set(entries) != INFRA | set(LAYOUTS) | {RECEIPT}:
        errors.append('Tracked file inventory differs from the explicit allowlist.')
    root_license = entries.get(LICENSE, ('', b''))[1]
    if (not root_license.startswith(b'# Free Community License 1.0\n')
            or digest(root_license) != license_sha256):
        errors.append('Missing or mismatched approved root license.')
    archives = {}
    for path, (mode, raw) in entries.items():
        if mode != '100644' or len(raw) > MAX_FILE:
            errors.append('Unsupported file mode or size.')
            continue
        if path in LAYOUTS:
            archives[path] = inspect_archive(raw, approved[path], errors)
        elif path in INFRA or path == RECEIPT:
            scan_text(raw, errors)
    expected_receipt = ''.join(f"{spec['sha256']}  {Path(path).name}\n" for path, spec in sorted(approved.items())).encode('ascii')
    if entries.get(RECEIPT, ('', b''))[1] != expected_receipt:
        errors.append('SHA256SUMS differs from the approved archive digests.')
    for path, member in LICENSE_MEMBERS.items():
        if archives.get(path, {}).get(member) != root_license:
            errors.append('Platform package license differs from approved root license.')
    apm = archives.get(APM, {})
    if apm:
        validate_apm(apm, errors)
        skill = scan_text(apm[SKILL], errors)
        if not re.match(r'\A---\nname: hello-world\ndescription: [^\n]+\n---\n\s*\S', skill):
            errors.append('Skill frontmatter or entrypoint body is invalid.')
        if not re.fullmatch(r'interface:\n  display_name: "[^"\n]+"\n  short_description: "[^"\n]+"\n', scan_text(apm[UI], errors)):
            errors.append('Invalid UI metadata.')
        native, m365 = archives.get(NATIVE, {}), archives.get(M365, {})
        if (native.get('hello-world/SKILL.md') != apm[SKILL]
                or native.get('hello-world/agents/openai.yaml') != apm[UI]
                or m365.get('SKILL.md') != apm[SKILL]):
            errors.append('Platform packages do not contain identical skill or UI bytes.')
    return errors


def staged_entries(root):
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=root)
    entries = {}
    for row in git('ls-files', '--stage', '-z').split(b'\0'):
        if not row:
            continue
        meta, name = row.split(b'\t', 1)
        mode, blob, stage = meta.decode('ascii').split()
        path = name.decode('utf-8')
        if stage != '0' or path in entries:
            raise ValueError('unmerged index')
        if mode != '100644' or int(git('cat-file', '-s', blob)) > MAX_FILE:
            entries[path] = (mode, b'\0' * (MAX_FILE + 1))
        else:
            entries[path] = (mode, git('cat-file', 'blob', blob))
    return entries


def main():
    try:
        errors = validate(staged_entries(Path(__file__).resolve().parents[1]))
    except (OSError, ValueError, UnicodeError, subprocess.SubprocessError):
        errors = ['Unable to inspect the Git index safely.']
    for error in sorted(set(errors)):
        print(error, file=sys.stderr)
    if errors:
        return 1
    print('Community publication validation passed.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
