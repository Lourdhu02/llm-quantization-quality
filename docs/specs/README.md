# Specs

**Status: Draft, v0.1.** These specs describe what the first version must do. They are written before any code and will change after the week-38 test. A change to a spec that affects which results are comparable needs an ADR ([docs/adr/](../adr/README.md)).

| Spec | What it defines | Main evidence |
|---|---|---|
| [functional-spec.md](functional-spec.md) | Users, user stories, scope and non-goals | [competitors.md](../research/competitors.md) |
| [prompt-set-spec.md](prompt-set-spec.md) | Prompt groups, size, licences and versioning | [technical-licensing.md](../research/technical-licensing.md) |
| [comparison-spec.md](comparison-spec.md) | Metrics, how they are computed, thresholds and what counts as a valid run | [technical-metrics.md](../research/technical-metrics.md), [technical-determinism.md](../research/technical-determinism.md) |
| [cli-spec.md](cli-spec.md) | Commands, options, exit codes and outputs of `quantkld` | [ADR 0010](../adr/0010-package-name-quantkld.md) |
| [server-adapter-contract.md](server-adapter-contract.md) | What every server adapter must do, and the planned adapters | [technical-server-logprobs.md](../research/technical-server-logprobs.md) |

The file layout that implements these specs is mapped in [ARCHITECTURE.md](../ARCHITECTURE.md#folders-and-modules).

Conventions: "must" is a requirement for v0.1; "should" is expected unless a reason is recorded; values marked *provisional* are set from the week-38 noise-floor measurement.
