# compare: comparison and metrics

**Planned, no code yet.**

Computes per-position KLD with a tail bucket, top-1 agreement, perplexity ratio and coverage; aggregates per group and overall with bootstrap intervals; applies the valid-run checks and the noise floor.

Implements: [comparison-spec.md](../../../docs/specs/comparison-spec.md) and [ADR 0007](../../../docs/adr/0007-top-k-kld-metric.md).

Naming: All arithmetic in float64. Every change here needs a golden-file update and, if it changes published numbers, an ADR ([docs/TESTING.md](../../../docs/TESTING.md)).

Tests: unit tests in [tests/unit/](../../../tests/unit/README.md); tests against recorded server replies in [tests/integration/](../../../tests/integration/README.md).
