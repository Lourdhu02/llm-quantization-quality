# promptset: prompt-set loading

**Planned, no code yet.**

Loads a prompt-set version from [prompts/](../../../prompts/README.md), checks its SHA-256 and exposes prompts in group order. Applies no chat template; the recorder does that once.

Implements: [prompt-set-spec.md](../../../docs/specs/prompt-set-spec.md).

Naming: Prompt-set names follow `<name>-<integer>`, for example `core-1`.

Tests: unit tests in [tests/unit/](../../../tests/unit/README.md); tests against recorded server replies in [tests/integration/](../../../tests/integration/README.md).
