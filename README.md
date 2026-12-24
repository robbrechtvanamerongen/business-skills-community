# Business Skills Community

Public distribution endpoint for reviewed Community skill packages. Editable development sources are maintained separately. This repository distributes ZIP archives, not the development tree.

## Community v0.2.0 — candidate

The proposed collection contains **Critical Thinking, Debate & Argumentation v0.2.0 Community edition** and **Hello World v0.1.0**. Critical Thinking supports problem framing, evidence and assumption review, argument construction, debate, Socratic inquiry, decisions under uncertainty, and interactive reasoning training. The Community edition preserves the runtime Markdown materials and optional JSON interchange schema (embedded as a Markdown code block); it has simplified interface metadata and no development-only code, icons or internal lifecycle records. It is advisory, not a certified learning or autonomous decision system.

A version in a filename does not establish a formal release. The v0.2.0 files are a candidate until expressly authorized in the immutable release notice. For the existing formally published pilot, see [v0.1.0](https://github.com/robbrechtvanamerongen/business-skills-community/releases/tag/v0.1.0).

## License and scope

Read [Free Community License 1.0](LICENSE.md) before downloading or installing. The proposed scope for v0.2.0 is the original Community skill instructions, accompanying public operational Markdown references (including the embedded interchange schema), minimal interface metadata, package manifests/lock within the four ZIP archives, and the installation instructions on this page. The same approved license text accompanies each ZIP. This is free for personal and internal business use, including ordinary paid work and internal adaptations, subject to the license terms; standalone resale, external redistribution and hosted access to the skill as a product require separate permission. It is not open source. Private development material, premium products, validation/CI infrastructure and third-party material are outside the grant. External research is cited or linked, not redistributed. Contact for separate permissions: [Robbrecht van Amerongen](https://amerongen.me/). Only the authorized immutable release notice identifies the exact licensed version.

| Package (candidate) | Intended client |
| --- | --- |
| [APM bundle (both skills)](dist/business-skills-community-0.2.0.zip) | Claude Code, GitHub Copilot, OpenAI Codex |
| [Native multi-skill ZIP](dist/skill.zip) | Native skill layout; confirm platform support before importing |
| [Critical Thinking Microsoft 365 Copilot ZIP](dist/critical-thinking-debate-argumentation-m365-copilot-0.2.0.zip) | Supported Copilot Chat / Copilot Studio skill upload |
| [Hello World Microsoft 365 Copilot ZIP](dist/hello-world-m365-copilot-0.2.0.zip) | Supported Copilot Chat / Copilot Studio skill upload |

Download from the authorized release once published. Verify the archive digest against [SHA256SUMS](dist/SHA256SUMS) from the same version (for all four downloaded archives: `sha256sum --check SHA256SUMS`). These checksums detect changes; they are not signatures.

## Install an APM bundle

With APM 0.35.1 installed, use a new disposable project and the downloaded local ZIP. Choose one target:

```sh
apm install ./business-skills-community-0.2.0.zip --target claude
apm install ./business-skills-community-0.2.0.zip --target copilot
apm install ./business-skills-community-0.2.0.zip --target codex
```

This is local bundle deployment, not a direct Git dependency. APM commands: [v0.35.1 documentation](https://github.com/microsoft/apm/blob/v0.35.1/docs/src/content/docs/consumer/deploy-a-bundle.md). Native client imports and live model behavior are separate acceptance tests; CLI installation and structural validation do not establish clinical, learning or decision efficacy. Do not assume a platform supports a multi-skill native ZIP merely because the archive layout validates.

Explicitly invoke `critical-thinking-debate-argumentation` to challenge assumptions or practice argumentation, e.g. “Use Critical Thinking, Debate & Argumentation to examine this decision.” For an explicit training request, one question at a time is intended. Hello World remains a distribution smoke-test skill; its expected explicit response is `Hello, World! [APM-COMMUNITY-HELLO-001]`. An ordinary greeting should not invoke it. A response marker alone does not establish installation provenance or successful distribution.

See the [security policy](SECURITY.md) and [publication process](docs/publication-process.md).
