# report: results and report

**Planned, no code yet.**

Writes result files, validates them against the result schema, and builds the README table and the static page in [site/](../../../site/README.md) from [results/](../../../results/README.md).

Implements: [RESULTS.md](../../../docs/RESULTS.md).

Naming: Result file names follow `<model>__<quant-format>__<quant-id>__<server>__<date>.json`.

Tests: unit tests in [tests/unit/](../../../tests/unit/README.md); tests against recorded server replies in [tests/integration/](../../../tests/integration/README.md).
