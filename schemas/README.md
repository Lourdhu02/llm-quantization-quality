# schemas

JSON Schemas for the result file and the fingerprint manifest, so that CI, the sibling Local Coding Agent Diagnostics project and other tools can check files without the package. `quantkld validate` applies the same rules and more (checksums, file names, metric ranges).

Implements: [docs/RESULTS.md](../docs/RESULTS.md), [docs/FINGERPRINT-FORMAT.md](../docs/FINGERPRINT-FORMAT.md) and [ADR 0005](../docs/adr/0005-results-feed-coding-agent-diagnostics.md).

| File | Describes |
|---|---|
| [result-0.schema.json](result-0.schema.json) | Result files with `result_format` 0.x |
| [fingerprint-manifest-0.schema.json](fingerprint-manifest-0.schema.json) | Fingerprint `manifest.json` with `format_version` 0.x |

## Rules

- One schema per file kind and major version: `result-<major>`, `fingerprint-manifest-<major>`.
- A breaking change makes a new major schema and needs an ADR; the old one stays.
- Tests check that files written by the tool validate against these schemas.
