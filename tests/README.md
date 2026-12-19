# tests

Tests will live here once code exists. Policy: [docs/TESTING.md](../docs/TESTING.md).

| Folder | Kind | Network or GPU |
|---|---|---|
| [unit/](unit/README.md) | Unit and golden-file tests | No |
| [integration/](integration/README.md) | Adapters and the CLI against recorded server replies; live tests marked and skipped by default | Live tests only |
| [fixtures/](fixtures/README.md) | Recorded server replies, tiny fingerprints and golden files | No |

Rules: the default `uv run pytest` run uses no network, clock or randomness without a fixed seed. Test files mirror module names in `src/quantkld/`.
