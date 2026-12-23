"""Synthetic multi-skill regressions; no customer material or live secrets."""
import io
import json
import sys
import unittest
import zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import community_v4 as v


class ValidationTests(unittest.TestCase):
    def setUp(self):
        # The real, previously approved pilot license is a public infrastructure file.
        self.license = (Path(__file__).resolve().parents[1] / "LICENSE.md").read_bytes()
        self.version = "0.2.0"
        self.skills = {}
        self.members = {}
        for slug in ("synthetic-alpha", "synthetic-beta"):
            files = {"SKILL.md": f"---\nname: {slug}\ndescription: Synthetic test only.\n---\nReturn test marker.\n".encode(),
                     "references/sample.md": b"Synthetic reference only.\n"}
            self.skills[slug] = {"version": "0.0.1", "files": {p:v.digest(b) for p,b in files.items()}}
            self.members[slug] = {**files, "LICENSE.md":self.license}
        bundle = {"plugin.json": v.manifest(self.version)}
        native = {}
        self.archives = {}
        for slug, files in self.members.items():
            bundle.update({f"skills/{slug}/{p}":raw for p,raw in files.items()})
            native.update({f"{slug}/{p}":raw for p,raw in files.items()})
            self.archives[f"dist/{slug}-m365-copilot-{self.version}.zip"] = files.copy()
        bundle["apm.lock.yaml"] = v.apm_lock(bundle)
        self.apm = f"dist/business-skills-community-{self.version}.zip"
        self.archives[self.apm] = bundle
        self.archives["dist/skill.zip"] = native
        self.policy = {"schema":4,"version":self.version,"license_sha256":v.LICENSE_SHA,"skills":self.skills,"archives":{}}
        self.payload = {"LICENSE.md": self.license}
        self.refresh()

    def refresh(self):
        for path, members in self.archives.items():
            raw = v.canonical_zip(members)
            self.payload[path] = raw
            self.policy["archives"][path] = {"sha256":v.digest(raw),"members":{p:v.digest(b) for p,b in members.items()}}
        self.payload[v.POLICY] = v.json_bytes(self.policy)
        self.payload[v.RECEIPT] = v.checksum_receipt(self.policy["archives"])

    def fails(self):
        with self.assertRaises((ValueError, KeyError, zipfile.BadZipFile)):
            v.verify_payload(self.payload)

    def test_two_skills(self):
        self.assertEqual(len(v.verify_payload(self.payload)["skills"]),2)

    def test_deterministic_zip(self):
        files = self.archives[self.apm]
        self.assertEqual(v.canonical_zip(files),v.canonical_zip(dict(reversed(list(files.items())))))

    def test_private_loose_file(self):
        self.payload["private.md"] = b"fixture"
        self.fails()

    def test_missing_archive(self):
        del self.payload["dist/skill.zip"]
        self.fails()

    def test_unknown_member_even_with_updated_policy(self):
        self.archives[self.apm]["extra.md"] = b"fixture"
        self.refresh()
        self.fails()

    def test_cross_platform_mismatch_even_with_updated_policy(self):
        self.archives["dist/skill.zip"]["synthetic-alpha/SKILL.md"] += b"mutation"
        self.refresh()
        self.fails()

    def test_license_mismatch_even_with_updated_policy(self):
        self.archives["dist/skill.zip"]["synthetic-alpha/LICENSE.md"] += b"mutation"
        self.refresh()
        self.fails()

    def test_modified_lock_even_with_updated_policy(self):
        self.archives[self.apm]["apm.lock.yaml"] += b"dependencies: [bad]"
        self.refresh()
        self.fails()

    def test_hidden_trailer_even_with_updated_policy(self):
        self.payload[self.apm] += b"trailer"
        self.policy["archives"][self.apm]["sha256"] = v.digest(self.payload[self.apm])
        self.payload[v.POLICY] = v.json_bytes(self.policy)
        self.payload[v.RECEIPT] = v.checksum_receipt(self.policy["archives"])
        self.fails()

    def test_traversal(self):
        self.skills["synthetic-alpha"]["files"]["../escape.md"] = "0"*64
        self.refresh()
        self.fails()

    def test_invalid_slug(self):
        self.skills["../escape"] = self.skills["synthetic-alpha"]
        self.refresh()
        self.fails()

    def test_token_rejected_without_leak(self):
        fake = b"gh"+b"p_"+b"X"*36
        with self.assertRaises(ValueError) as error:
            v.scan(fake)
        self.assertNotIn(fake.decode(), str(error.exception))

    def test_control_character(self):
        with self.assertRaises(ValueError):
            v.scan("hidden\u200b".encode())

    def test_duplicate_json_key(self):
        self.payload[v.POLICY] = b'{"schema":4,"schema":4}'
        self.fails()

    def test_tracked_mode_rejected(self):
        entries = {p:("100644",raw) for p,raw in self.payload.items()}
        entries["LICENSE.md"] = ("120000",self.license)
        self.assertTrue(v.validate_snapshot(entries, {"LICENSE.md",v.POLICY}))

    def test_receipt_mismatch(self):
        self.payload[v.RECEIPT] = b"wrong"
        self.fails()

    def test_version_collision(self):
        self.policy["version"] = "0.1.0"
        self.payload[v.POLICY] = v.json_bytes(self.policy)
        self.fails()


if __name__ == "__main__":
    unittest.main()
