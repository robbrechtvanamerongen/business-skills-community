# Business Skills Community

Public distribution endpoint for the Hello World smoke-test skill. Editable development sources are maintained separately. This repository distributes ZIP archives, not the development tree.

## Hello World 0.1.0 (candidate)

These archives contain identical skill instructions and no external dependencies. A version in a filename does not establish a formal release or license. Verify the review status before adopting them.

| Package | Intended client |
| --- | --- |
| [APM bundle](dist/business-skills-community-0.1.0.zip) | Claude Code, GitHub Copilot, OpenAI Codex |
| [Native skill ZIP](dist/skill.zip) | ChatGPT Skills, Claude.ai custom skills |
| [Microsoft 365 Copilot ZIP](dist/hello-world-m365-copilot-0.1.0.zip) | Supported Copilot Chat / Copilot Studio skill upload |

Download the intended archive and [SHA256SUMS](dist/SHA256SUMS) from the same reviewed commit. Verify the archive digest against the reviewed checksum before installation (for all three downloaded files: `sha256sum --check SHA256SUMS`). These checksums detect changes; they are not signatures.

## Install an APM bundle

With APM 0.35.1 installed, use a new disposable project and the downloaded local ZIP. Choose one target:

```sh
apm install ./business-skills-community-0.1.0.zip --target claude
apm install ./business-skills-community-0.1.0.zip --target copilot
apm install ./business-skills-community-0.1.0.zip --target codex
```

This is local bundle deployment, not a direct Git dependency. The previous `apm install owner/repo` approach is not supported on the ZIP-only layout. Existing pinned installs can still reference the previously tested public commit; do not silently repoint marketplace entries to this layout. APM commands: [v0.35.1 documentation](https://github.com/microsoft/apm/blob/v0.35.1/docs/src/content/docs/consumer/deploy-a-bundle.md).

For ChatGPT or Claude.ai, use the native skill ZIP upload if enabled. For Microsoft 365 Copilot, use its own skill ZIP import if supported by your tenant. These native uploads are separate from APM; actual client imports and behavior are not certified by CLI tests.

Explicitly invoke `hello-world` (for example, "Run the hello-world skill."). Expected output:

```text
Hello, World! [APM-COMMUNITY-HELLO-001]
```

An ordinary greeting should not invoke it. The marker alone does not establish installation provenance or successful distribution. See [security policy](SECURITY.md) and [publication process](docs/publication-process.md).
