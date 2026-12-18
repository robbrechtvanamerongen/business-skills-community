"""Regression tests against the exact tracked candidate, including hostile ZIPs."""
import io
import json
import sys
import tempfile
import unittest
import warnings
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from validate_community import (APM, M365, NATIVE, POLICY, RECEIPT, SKILL, UI, LICENSE, LICENSE_MEMBERS,
                                canonical_zip, digest, staged_entries, validate)

from verify_apm_release import ARCHIVE, SHA256, SIZE, verify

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

    def test_missing_root_license(self):
        del self.entries[LICENSE]
        self.assertIn('Missing or mismatched approved root license.', validate(self.entries))

    def test_root_license_modified(self):
        self.put(LICENSE, self.entries[LICENSE][1] + b'changed')
        self.assertIn('Missing or mismatched approved root license.', validate(self.entries))

    def test_invalid_license_digest(self):
        self.policy['license_sha256'] = 'wrong'
        self.put(POLICY, json.dumps(self.policy).encode())
        self.assertIn('Invalid or missing publication allowlist.', validate(self.entries))

    def test_license_absent_from_package_even_with_updated_policy(self):
        files = self.members(M365)
        del files[LICENSE_MEMBERS[M365]]
        self.approve(M365, canonical_zip(files), files)
        self.assertIn('Invalid or missing publication allowlist.', validate(self.entries))

    def test_changed_license_even_with_updated_archive_policy(self):
        for path in (M365, NATIVE):
            with self.subTest(path=path):
                self.setUp()
                files = self.members(path)
                files[LICENSE_MEMBERS[path]] += b'changed'
                self.approve(path, canonical_zip(files), files)
                self.assertIn('Platform package license differs from approved root license.', validate(self.entries))

    def test_apm_changed_license_with_valid_updated_lock_and_policy(self):
        files = self.members(APM)
        files[LICENSE_MEMBERS[APM]] += b'changed'
        lock = "lockfile_version: '1'\ndependencies: []\npack:\n  format: claude-plugin\n  target: all\n  bundle_files:\n"
        for name in sorted(set(files) - {'apm.lock.yaml'}):
            lock += f'    {name}: {digest(files[name])}\n'
        files['apm.lock.yaml'] = lock.encode('ascii')
        self.approve(APM, canonical_zip(files), files)
        errors = validate(self.entries)
        self.assertIn('Platform package license differs from approved root license.', errors)
        self.assertNotIn('Invalid APM identity, dependency-free manifest or bundle lock.', errors)

    def test_all_license_copies_equal_root(self):
        for path, member in LICENSE_MEMBERS.items():
            self.assertEqual(self.members(path)[member], self.entries[LICENSE][1])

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
        self.put(POLICY, b'{"schema":3,"schema":3,"archives":{}}')
        self.assertTrue(validate(self.entries))


class APMPinTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.archive = Path(tmp.name) / ARCHIVE
        self.sidecar = Path(tmp.name) / (ARCHIVE + '.sha256')
        self.original = b'fixture archive'
        self.archive.write_bytes(self.original)
        self.pin = digest(self.original)
        self.sidecar.write_bytes(self.record(self.pin))

    def record(self, value):
        return f'{value}  {ARCHIVE}\n'.encode('ascii')

    def check(self):
        verify(self.archive, self.sidecar, expected_digest=self.pin,
               expected_size=len(self.original))

    def test_exact_fixture(self):
        self.check()

    def test_archive_modified_same_size(self):
        self.archive.write_bytes(b'X' + self.original[1:])
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            self.check()

    def test_wrong_archive_size(self):
        self.archive.write_bytes(self.original + b'x')
        with self.assertRaisesRegex(ValueError, 'size'):
            self.check()

    def test_both_files_substituted(self):
        altered = b'X' + self.original[1:]
        self.archive.write_bytes(altered)
        self.sidecar.write_bytes(self.record(digest(altered)))
        with self.assertRaisesRegex(ValueError, 'checksum'):
            self.check()

    def test_wrong_sidecar_digest(self):
        self.sidecar.write_bytes(self.record('0' * 64))
        with self.assertRaisesRegex(ValueError, 'checksum'):
            self.check()

    def test_malformed_sidecar(self):
        for raw in (self.record(self.pin) + b'extra',
                    self.record(self.pin).replace(ARCHIVE.encode(), b'other.tar.gz'),
                    self.record(self.pin).replace(b'\n', b''),
                    b'\xff'):
            with self.subTest(raw=raw):
                self.sidecar.write_bytes(raw)
                with self.assertRaisesRegex(ValueError, 'checksum'):
                    self.check()

    def test_reviewed_real_pin_and_sidecar_metadata(self):
        self.assertEqual(SHA256, 'e7f06b9c80e26152ab579fe50d7dcd3d76ebbd8eacd44eed424e39880044eb3e')
        self.assertEqual(SIZE, 15229864)
        self.assertEqual(len(self.record(SHA256)), 90)
        self.assertEqual(digest(self.record(SHA256)),
                         '00ee5f0080c05439bdf50b844be38a42c6bdfdc723ad8cce39d5a3263983ca88')

    def test_workflow_verifies_before_extract_and_execute(self):
        text = (ROOT / '.github/workflows/community-validation.yml').read_text()
        verify_line = 'python3 "$GITHUB_WORKSPACE/scripts/verify_apm_release.py" "$archive" "$archive.sha256"'
        self.assertIn('releases/download/v0.35.1', text)
        self.assertEqual(text.count(verify_line), 1)
        self.assertLess(text.index(verify_line), text.index('tar -xzf "$archive"'))
        self.assertLess(text.index('tar -xzf "$archive"'), text.index('"$apm_bin" --version'))


if __name__ == '__main__':
    unittest.main()
