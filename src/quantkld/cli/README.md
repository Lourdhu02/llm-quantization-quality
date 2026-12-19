# cli: command line

**Planned, no code yet.**

The `quantkld` command: `probe`, `fingerprints list|fetch`, `compare`, `record`, `noise-floor`, `validate` and `report`. Parses options, maps errors to exit codes and prints summaries. Holds no scoring logic.

Implements: [cli-spec.md](../../../docs/specs/cli-spec.md).

Naming: One file per command. Exit codes are defined once and shared.

Tests: unit tests in [tests/unit/](../../../tests/unit/README.md); tests against recorded server replies in [tests/integration/](../../../tests/integration/README.md).
