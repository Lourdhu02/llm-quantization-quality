# 0006. Python toolchain: uv, ruff, mypy and pytest

- Status: Accepted
- Date: 2026-12-18
- Deciders: Lourdhu02

## Context

The tool will be a Python command-line package published to PyPI. A solo maintainer needs one fast, reproducible setup that contributors on Linux, Windows and macOS can follow, and that CI runs the same way.

## Decision

- uv for Python versions, environments, the lock file and builds.
- ruff for lint and format; mypy for type checks; pytest for tests.
- Python 3.11 to 3.13 on Linux, Windows and macOS in CI.
- PyPI releases through trusted publishing from a tagged GitHub Actions run, with a build provenance attestation.

Commands are in [DEVELOPMENT.md](../DEVELOPMENT.md) and the release flow is in [RELEASES.md](../RELEASES.md).

## Consequences

- `uv.lock` is committed and CI installs with `uv sync --locked`.
- No PyPI token is stored in the repository or its secrets.
- Dependabot updates both GitHub Actions and the uv lock file.

## Alternatives considered

- pip with pip-tools, or Poetry: more separate tools to configure for environments, locking and Python versions.
- Black and flake8: replaced by ruff alone.
