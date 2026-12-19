# tests/integration

Tests that run a server adapter or the whole CLI against recorded replies from [fixtures/](../fixtures/README.md), and live tests against a real server.

Covers: [server-adapter-contract.md](../../docs/specs/server-adapter-contract.md) and [cli-spec.md](../../docs/specs/cli-spec.md).

Rules:

- Live tests are marked and skipped unless asked for; they never run in CI.
- Live tests read the server address from an environment variable and never write it to output.
- Naming: `test_<adapter>_<server-version>_<topic>` for adapter tests, `test_cli_<command>` for CLI tests.
