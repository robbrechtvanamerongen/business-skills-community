"""Regression tests against the exact tracked candidate, including hostile ZIPs."""
import io
import json
import sys
import unittest
import warnings
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from validate_community import (APM, M365, NATIVE, POLICY, RECEIPT, SKILL, UI,
                                canonical_zip, digest, staged_entries, validate)

ROOT = Path(__file__).resolve().parents[1]


class PublicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = staged_entries(ROOT)

    def setUp(self):
        self.entries = dict(self.baseline)
        self.policy = json.loads(self.entries[POLICY][1])

    def put(self, path, raw):
        self.entries[path] = ('100644', raw)

    def approve(self, path, raw, members=None):
        self.put(path, raw)
        spec = self.policy['archives'][path]
        spec['sha256'] = digest(raw)
        if members is not None:
            spec['members'] = {name: digest(data) for name, data in members.items()}
        self.put(POLICY, json.dumps(self.policy).encode())
        self.put(RECEIPT, ''.join(f"{v['sha256']}  {Path(p).name}\n" for p, v in sorted(self.policy['archives'].items())).encode())

    def members(self, path):
        with zipfile.ZipFile(io.BytesIO(self.entries[path][1])) as z:
            return {name: z.read(name) for name in z.namelist()}

    def test_valid(self):
        self.assertEqual(validate(self.entries), [])

    def test_loose_development_source(self):
        self.put('.apm/skills/hello-world/SKILL.md', b'public')
        self.assertIn('Tracked file inventory differs from the explicit allowlist.', validate(self.entries))

    def test_unexpected_file(self):
        self.put('private.md', b'dummy')
        self.assertTrue(validate(self.entries))

    def test_missing_archive(self):
        del self.entries[APM]
        self.assertTrue(validate(self.entries))

    def test_changed_archive(self):
        self.put(APM, self.entries[APM][1] + b'extra')
        self.assertIn('Archive SHA-256 mismatch.', validate(self.entries))

    def test_member_changed_with_new_outer_hash(self):
        files = self.members(APM)
        files[SKILL] += b'changed\n'
        self.approve(APM, canonical_zip(files))
        self.assertIn('Archive member SHA-256 mismatch.', validate(self.entries))

    def test_unexpected_member_even_with_updated_policy(self):
        files = self.members(APM)
        files['unexpected.txt'] = b'dummy'
        self.approve(APM, canonical_zip(files), files)
        self.assertTrue(validate(self.entries))

    def test_traversal_member(self):
        files = self.members(M365)
        files['../outside'] = b'dummy'
        self.approve(M365, canonical_zip(files))
        self.assertTrue(validate(self.entries))

    def test_duplicate_member(self):
        buf = io.BytesIO()
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', UserWarning)
            with zipfile.ZipFile(buf, 'w') as archive:
                archive.writestr('SKILL.md', b'one')
                archive.writestr('SKILL.md', b'two')
        self.approve(M365, buf.getvalue())
        self.assertTrue(validate(self.entries))

    def test_symlink_member(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w') as archive:
            info = zipfile.ZipInfo('SKILL.md')
            info.create_system = 3
            info.external_attr = 0o120777 << 16
            archive.writestr(info, b'elsewhere')
        self.approve(M365, buf.getvalue())
        self.assertTrue(validate(self.entries))

    def test_trailing_payload_even_with_new_outer_hash(self):
        self.approve(APM, self.entries[APM][1] + b'hidden')
        self.assertTrue(any('noncanonical ZIP' in e for e in validate(self.entries)))

    def test_symlink_tracked_file(self):
        self.entries['README.md'] = ('120000', b'elsewhere')
        self.assertTrue(validate(self.entries))

    def test_dependency_manifest_rejected(self):
        files = self.members(APM)
        manifest = json.loads(files['plugin.json'])
        manifest['dependencies'] = ['unapproved']
        files['plugin.json'] = json.dumps(manifest).encode()
        self.approve(APM, canonical_zip(files), files)
        self.assertIn('Invalid APM identity, dependency-free manifest or bundle lock.', validate(self.entries))

    def test_tampered_lock_rejected(self):
        files = self.members(APM)
        files['apm.lock.yaml'] += b'extra: true\n'
        self.approve(APM, canonical_zip(files), files)
        self.assertIn('Invalid APM identity, dependency-free manifest or bundle lock.', validate(self.entries))

    def test_cross_platform_mismatch(self):
        files = self.members(NATIVE)
        files['hello-world/SKILL.md'] += b'changed\n'
        self.approve(NATIVE, canonical_zip(files), files)
        self.assertIn('Platform packages do not contain identical skill or UI bytes.', validate(self.entries))

    def test_fake_token_without_echo(self):
        token = b'gh' + b'p_' + b'A' * 36
        files = self.members(M365)
        files['SKILL.md'] += token
        self.approve(M365, canonical_zip(files), files)
        errors = validate(self.entries)
        self.assertIn('Possible credential detected; investigate privately.', errors)
        self.assertNotIn(token.decode(), str(errors))

    def test_hidden_character(self):
        self.put('README.md', 'public\u200b'.encode())
        self.assertIn('Hidden/control characters are forbidden.', validate(self.entries))

    def test_bad_receipt(self):
        self.put(RECEIPT, b'wrong')
        self.assertTrue(validate(self.entries))

    def test_missing_allowlist(self):
        del self.entries[POLICY]
        self.assertTrue(validate(self.entries))

    def test_duplicate_policy_key(self):
        self.put(POLICY, b'{"schema":2,"schema":2,"archives":{}}')
        self.assertTrue(validate(self.entries))


if __name__ == '__main__':
    unittest.main()
