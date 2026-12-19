# recorder: reference recorder

**Planned, no code yet.**

Runs a prompt set against a full-precision model on a server, applies the chat template once, stores token ids, score masks and the top `k_ref` alternatives (at least 64), and measures the noise floor from a second recording.

Implements: [comparison-spec.md](../../../docs/specs/comparison-spec.md#recording-rules-for-the-reference).

Naming: Used by `quantkld record` and `quantkld noise-floor` only.

Tests: unit tests in [tests/unit/](../../../tests/unit/README.md); tests against recorded server replies in [tests/integration/](../../../tests/integration/README.md).
