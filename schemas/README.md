# schemas

Machine-readable schemas for the result file and the fingerprint manifest will live here, so that CI, the sibling Local Coding Agent Diagnostics project and other tools can validate files without the package. None exist yet.

Implements: [docs/RESULTS.md](../docs/RESULTS.md), [docs/FINGERPRINT-FORMAT.md](../docs/FINGERPRINT-FORMAT.md) and [ADR 0005](../docs/adr/0005-results-feed-coding-agent-diagnostics.md).

## Rules

- One schema per file kind and major version: `result-<major>`, `fingerprint-manifest-<major>`.
- A breaking change makes a new major schema and needs an ADR; the old one stays.
