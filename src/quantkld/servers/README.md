# servers: server adapters

**Planned, no code yet.**

One adapter per server family: `vllm`, `sglang`, `trtllm` and `llamacpp` (experimental). Each declares its capabilities, sends token ids, and returns per-position logprobs keyed by token id. Also holds the capability probe used by `quantkld probe`.

Implements: [server-adapter-contract.md](../../../docs/specs/server-adapter-contract.md) and [ADR 0009](../../../docs/adr/0009-supported-servers-v0-1.md).

Naming: One file per adapter, named after the adapter (`vllm`, `sglang`, `trtllm`, `llamacpp`). Recorded responses for tests go in [tests/fixtures/servers/](../../../tests/fixtures/README.md).

Tests: unit tests in [tests/unit/](../../../tests/unit/README.md); tests against recorded server replies in [tests/integration/](../../../tests/integration/README.md).
