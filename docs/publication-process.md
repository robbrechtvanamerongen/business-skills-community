# Controlled community publication

## Trust boundary

The public repository is a distribution endpoint, not a development mirror. Keep development sources, premium skills, internal tests and credentials outside this repository, including Git history, pull requests, issues, workflow logs and artifacts. A public branch is public even if its pull request is a draft. Removing loose files does not remove previously public revisions or installed copies. ZIP files are readable and do not provide access control or DRM.

## Publish from a trusted private environment

1. Select an explicitly approved public skill and version. Check rights to publish and distribute every byte, including examples, metadata, assets and references.
2. Build an isolated candidate based on the current public main. Copy only reviewed distribution archives and their checksum receipt into `dist/`. Never mirror a development repository or copy its `.git` directory.
3. Review the complete candidate and its diff for confidential content, secrets, private dependencies, unsafe instructions and unintended scope expansion. Review policy/validator changes separately before upload; use the trusted approved validator for its supported format. A format migration requires independent review and negative tests of the new validator. Never treat a candidate-modified policy or a new digest as authorization.
4. Check exact archive SHA-256 and member digests, inventory and regular-text contents. The licensed Hello World candidate policy permits only the three fixed archive layouts, a root LICENSE.md with the exact same license bytes in every archive, dependency-free manifest/lock, deterministic uncompressed ZIPs and matching skill bytes. The release notice must identify the exact licensed files and contact; candidate policy changes do not authorize a license grant. New versions or formats need explicit review. Run the validator, negative tests, secret scanning and an APM install in a disposable environment. Obtain explicit owner authorization for the exact public candidate before uploading.
5. Push only the reviewed public snapshot to a new branch, using a dedicated identity scoped to this public repository (contents and pull requests only as needed). Keep its credential in the trusted publishing environment, never in this repository. Open a PR; do not bypass branch protection.
6. Review the exact PR head and require successful CI. Merge only with owner authorization. Protect version tags against modification and deletion. Verify anonymous archive download and installation by the resulting exact public commit and, after release, by version tag. Record reviewed commit, archive hashes and version in release notes. Tag creation, license and formal release require separate approval.

This is a manual, fail-closed publication procedure. An automated private-to-public exporter is not installed here and must be designed and approved in the private publishing environment before activation.

## Required repository settings (owner)

- Protect the default branch with a ruleset requiring pull requests, blocking force pushes and deletion, requiring conversation resolution, and requiring both successful checks (`Publication validator` and `APM installation`). Require branches to be up to date.
- Keep the bypass list empty. Require a second approver and CODEOWNERS review when a second authorized maintainer is available; until then the sole owner must review the changes personally.
- Enable secret scanning, push protection, private vulnerability reporting and relevant dependency security alerts. Enable two-factor authentication.
- Restrict Actions to read-only by default and trusted SHA-pinned actions. Require approval for all external contributors. Do not use self-hosted runners for public PRs. Do not expose private secrets to this repository.
- Protect version tags, review workflow and allowlist changes, and decide the public license explicitly before promoting general-purpose skills.

## Incident handling

Stop publication and warn affected users if unsafe or confidential content has been distributed. Revoke exposed credentials immediately; removing a file or PR is not enough. Assess the affected commits, caches, forks, tags and installed copies. Use private security reporting and a reviewed remediation release. Never reproduce secrets in logs or public reports.

## CI limits

The validator checks the complete tracked inventory, ZIP SHA-256 digests and member hashes, exact archive layouts and canonical bytes without extracting members. It rejects loose skill sources, symlinks, unsupported modes, oversized files, malformed or dependency-bearing manifests, mismatched platform contents and selected credential/control-character patterns. These checks are not comprehensive DLP, secret scanning, rights verification or independent artifact signing. Review policy changes in a trusted environment. CI runs after public upload and cannot prevent earlier disclosure. Both required job names remain unchanged. The APM installation test uses isolated consumers and verifies deployed skill and license bytes plus lockfile, not actual language-model behavior or native UI imports. The CI pins the Linux x86_64 APM v0.35.1 archive SHA-256 to `e7f06b9c80e26152ab579fe50d7dcd3d76ebbd8eacd44eed424e39880044eb3e` and size to 15,229,864 bytes, and requires the publisher checksum file to match the pinned digest before extraction or execution. The pin was cross-checked against the [GitHub release metadata](https://api.github.com/repos/microsoft/apm/releases/tags/v0.35.1) and [individual asset metadata](https://api.github.com/repos/microsoft/apm/releases/assets/737095982) on 2026-12-18. The checksum file's own metadata digest matches the exact expected checksum record. This guards against subsequent upstream substitution of both files; it is not an independent build attestation or signature. The upstream release is mutable. Review upstream trust and explicitly review any pin change before merging. Direct repository dependency and marketplace resolution require a separately validated distribution layout; a ZIP-only main must not be presented as a drop-in replacement for the older Git package.
