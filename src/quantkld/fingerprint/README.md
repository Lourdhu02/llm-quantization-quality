# fingerprint: fingerprint files

**Planned, no code yet.**

Reads, writes and verifies fingerprint directories: `manifest.json`, `prompts.parquet` and `topk-NNNNN.parquet`. Checks format version, sizes and every SHA-256 before reading records. Never unpickles anything.

Implements: [FINGERPRINT-FORMAT.md](../../../docs/FINGERPRINT-FORMAT.md) and [ADR 0008](../../../docs/adr/0008-fingerprint-file-format.md).

Naming: Readers for an older format major version stay for one minor tool release after a new major ([docs/RELEASES.md](../../../docs/RELEASES.md)).

Tests: unit tests in [tests/unit/](../../../tests/unit/README.md); tests against recorded server replies in [tests/integration/](../../../tests/integration/README.md).
