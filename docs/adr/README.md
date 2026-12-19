# Architecture Decision Records

Decisions that change the fingerprint format, prompt set, scoring, supported servers, results policy or toolchain are recorded here. Process: [GOVERNANCE.md](../../GOVERNANCE.md).

## How to add one

1. Copy [0000-template.md](0000-template.md) to the next number, with a short kebab-case title.
2. Set the status to Proposed and open a pull request titled `docs(adr): <title>`.
3. Leave it open for comment for at least 7 days.
4. On merge, set the status to Accepted or Rejected. To change an accepted decision, write a new ADR and mark the old one Superseded with a link.

Statuses: Proposed, Accepted, Rejected, Superseded.

## Index

| ADR | Title | Status |
|---|---|---|
| [0001](0001-record-architecture-decisions.md) | Record architecture decisions | Accepted |
| [0002](0002-published-reference-fingerprint.md) | Compare quants with a published reference fingerprint | Proposed |
| [0003](0003-versioned-fingerprint-format.md) | Version the fingerprint format separately from the tool | Accepted |
| [0004](0004-probe-openai-compatible-endpoints.md) | Probe OpenAI-compatible endpoints with logprobs | Proposed |
| [0005](0005-results-feed-coding-agent-diagnostics.md) | Results feed the Local Coding Agent Diagnostics table | Accepted |
| [0006](0006-python-toolchain.md) | Python toolchain: uv, ruff, mypy and pytest | Accepted |
| [0007](0007-top-k-kld-metric.md) | Primary metric: top-k KL divergence with a tail bucket | Accepted |
| [0008](0008-fingerprint-file-format.md) | Fingerprint files: Parquet plus a JSON manifest | Accepted |
| [0009](0009-supported-servers-v0-1.md) | Supported servers for v0.1 | Proposed |
| [0010](0010-package-name-quantkld.md) | Package and command name: quantkld | Accepted |
