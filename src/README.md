# src

Source code of the `quantkld` package will live here, in the `src/` layout that uv builds. There is no code yet.

| Folder | Module | Implements |
|---|---|---|
| [quantkld/](quantkld/README.md) | The package | All specs in [docs/specs/](../docs/specs/README.md) |

Rules:

- Only the `quantkld` package lives under `src/`. Scripts go in [scripts/](../scripts/README.md), examples in [examples/](../examples/README.md).
- The package name comes from [ADR 0010](../docs/adr/0010-package-name-quantkld.md).
- `pyproject.toml` and `uv.lock` will sit at the repository root when code starts ([docs/DEVELOPMENT.md](../docs/DEVELOPMENT.md)).
