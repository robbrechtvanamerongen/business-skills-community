# Business Skills Community

Practical AI agent skills for everyday professional work. Use them to challenge assumptions, evaluate evidence, build stronger arguments and practise reasoning with your AI assistant.

The Community collection is free for personal and internal business use under the [Free Community License 1.0](LICENSE.md). Download the reviewed, versioned skill packages below, rather than cloning this repository to install them.

**[Download the current collection — Community v0.2.0](https://github.com/robbrechtvanamerongen/business-skills-community/releases/tag/v0.2.0)** · Published 24 December 2026.

## Skills included

| Skill | Version | What it helps you do |
| --- | --- | --- |
| **Critical Thinking, Debate & Argumentation** | 0.2.0 | Frame the right problem, test assumptions and competing explanations, evaluate logic and evidence, construct arguments, debate alternatives and make better-informed decisions under uncertainty. Includes interactive critical-thinking training. |
| **Hello World** | 0.1.0 | A small installation and invocation test to help verify that a client can discover and use a skill. |

### Try Critical Thinking

Ask your AI assistant to use Critical Thinking, Debate & Argumentation:

> Our pilot reduced the time to prepare a quote from ten days to seven. The pilot only included standard quotes. What should we investigate before expanding it?

Other ways to use the skill:

- Challenge the assumptions behind a business case or architecture decision.
- Find the strongest counterargument to your preferred solution.
- Compare alternatives fairly against your evidence and constraints.
- Practise critical thinking through interactive exercises and feedback.

The skill is advisory. It supports human reasoning rather than replacing professional judgment or making decisions on your behalf.

## Download and install

Use the attached assets from the [immutable Community v0.2.0 release](https://github.com/robbrechtvanamerongen/business-skills-community/releases/tag/v0.2.0), not GitHub's automatically generated source archives.

| Package | Intended client |
| --- | --- |
| [APM bundle (both skills)](https://github.com/robbrechtvanamerongen/business-skills-community/releases/download/v0.2.0/business-skills-community-0.2.0.zip) | Claude Code, GitHub Copilot, OpenAI Codex |
| [Native multi-skill ZIP](https://github.com/robbrechtvanamerongen/business-skills-community/releases/download/v0.2.0/skill.zip) | Clients supporting this native skill ZIP layout; confirm compatibility before importing |
| [Critical Thinking Microsoft 365 Copilot ZIP](https://github.com/robbrechtvanamerongen/business-skills-community/releases/download/v0.2.0/critical-thinking-debate-argumentation-m365-copilot-0.2.0.zip) | Supported Copilot Chat / Copilot Studio skill upload |
| [Hello World Microsoft 365 Copilot ZIP](https://github.com/robbrechtvanamerongen/business-skills-community/releases/download/v0.2.0/hello-world-m365-copilot-0.2.0.zip) | Installation smoke test for supported Copilot clients |

Check the files against the release's [SHA256SUMS](https://github.com/robbrechtvanamerongen/business-skills-community/releases/download/v0.2.0/SHA256SUMS). If you download all four ZIPs into the same directory, run `sha256sum --check SHA256SUMS`. These checksums detect changes; they are not signatures.

## Install an APM bundle

With APM 0.35.1 installed, use a new disposable project and the downloaded local ZIP. Choose one target:

```sh
apm install ./business-skills-community-0.2.0.zip --target claude
apm install ./business-skills-community-0.2.0.zip --target copilot
apm install ./business-skills-community-0.2.0.zip --target codex
```

This is local bundle deployment, not a direct Git dependency. See the [APM v0.35.1 documentation](https://github.com/microsoft/apm/blob/v0.35.1/docs/src/content/docs/consumer/deploy-a-bundle.md).

Once installed, explicitly invoke `critical-thinking-debate-argumentation` to examine a decision or practise argumentation. An explicit training request is intended to produce one question at a time. For the Hello World smoke test, explicitly invoke `hello-world`; the expected response is `Hello, World! [APM-COMMUNITY-HELLO-001]`. An ordinary greeting should not invoke it. A response marker alone does not establish installation provenance or successful distribution.

### What has been verified?

- Package integrity, archive layouts, 17 regression tests and anonymous release downloads.
- Isolated APM 0.35.1 installations of both skills for Claude Code, GitHub Copilot and OpenAI Codex.
- Native ZIP layouts have been checked structurally; independent native-client import and live model behavior acceptance remain open. Installation testing is not proof of learning or decision efficacy.

See the [release notes](https://github.com/robbrechtvanamerongen/business-skills-community/releases/tag/v0.2.0) for exact versions, assets and verification evidence. Do not assume that a client supports the native multi-skill layout solely because the archive validates.

## License and scope

Read [Free Community License 1.0](LICENSE.md) before downloading or installing. The Community skills are free for personal and internal business use, including ordinary paid work and internal adaptations, subject to the license terms. Standalone resale, external redistribution and hosted access to the skill as a product require separate permission. This is not an open-source license.

Only the authorized [immutable release notice](https://github.com/robbrechtvanamerongen/business-skills-community/releases/tag/v0.2.0) identifies the exact licensed materials: original skill instructions, accompanying public operational Markdown references (including the embedded interchange schema), minimal interface metadata, package manifests/lock and the installation instructions at the release commit. Private development material, premium products, validation/CI infrastructure and third-party material are outside the grant. External research is cited or linked, not redistributed.

This repository distributes reviewed ZIP archives, not editable development sources. A version in a filename alone does not establish formal release authorization. Previous releases remain available in [GitHub Releases](https://github.com/robbrechtvanamerongen/business-skills-community/releases), including [v0.1.0](https://github.com/robbrechtvanamerongen/business-skills-community/releases/tag/v0.1.0).

Learn more or contact [Robbrecht van Amerongen](https://amerongen.me/) about separate permissions. See the [security policy](SECURITY.md) and [publication process](docs/publication-process.md).
