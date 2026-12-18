"""Verify the exact reviewed APM v0.35.1 Linux x86_64 release before use."""
import hashlib
import sys
from pathlib import Path

ARCHIVE = 'apm-linux-x86_64.tar.gz'
# GitHub release asset 737095982, reviewed 2026-12-18.
SHA256 = 'e7f06b9c80e26152ab579fe50d7dcd3d76ebbd8eacd44eed424e39880044eb3e'
SIZE = 15229864


def verify(archive, sidecar, *, expected_digest=SHA256, expected_size=SIZE):
    """Check both upstream files against review-time constants, without execution."""
    if archive.name != ARCHIVE or sidecar.name != ARCHIVE + '.sha256':
        raise ValueError('Unexpected APM release filenames.')
    expected_record = f'{expected_digest}  {ARCHIVE}\n'.encode('ascii')
    with sidecar.open('rb') as stream:
        if stream.read(len(expected_record) + 1) != expected_record:
            raise ValueError('Publisher checksum differs from the reviewed APM pin.')
    if archive.stat().st_size != expected_size:
        raise ValueError('APM archive size differs from the reviewed size.')
    with archive.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != expected_digest:
            raise ValueError('APM archive differs from the reviewed SHA-256 pin.')


def main():
    if len(sys.argv) != 3:
        print('Usage: verify_apm_release.py ARCHIVE CHECKSUM', file=sys.stderr)
        return 1
    try:
        verify(Path(sys.argv[1]), Path(sys.argv[2]))
    except (OSError, ValueError):
        print('APM release verification failed; stop before extraction.', file=sys.stderr)
        return 1
    print('APM archive matches reviewed SHA-256, size and publisher checksum.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
