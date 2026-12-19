# Development

There is no code yet. The commands below apply once `pyproject.toml` and `uv.lock` exist; until then CI skips every Python job.

## Tooling

| Tool | Used for |
|---|---|
| [uv](https://docs.astral.sh/uv/) | Python versions, environments, the lock file and builds |
| [ruff](https://docs.astral.sh/ruff/) | Lint and format |
| [mypy](https://mypy.readthedocs.io/) | Type checks |
| [pytest](https://docs.pytest.org/) | Tests |
| [lychee](https://lychee.cli.rs/) | Relative link checks in Markdown |

Supported Python versions: 3.11, 3.12 and 3.13, on Linux, Windows and macOS. `pyproject.toml` must set `[tool.mypy] files` so that `uv run mypy` needs no arguments.

## Setup

```sh
uv sync
```

This creates `.venv/` from `uv.lock`, including development dependencies. Do not install the project with `pip` into a global environment.

Change dependencies with `uv add <package>` or `uv add --dev <package>`, and commit `pyproject.toml` and `uv.lock` together. Update one package with `uv lock --upgrade-package <package>`.

## Local checks

These match [.github/workflows/ci.yml](../.github/workflows/ci.yml). Run them before opening a pull request.

```sh
uv sync --locked
uv run ruff format --check .
uv run ruff check .
uv run mypy
uv run pytest
lychee --offline --no-progress './**/*.md'
```

Fix formatting and simple lint problems with `uv run ruff format .` and `uv run ruff check --fix .`. Build the package locally with `uv build`.

Tests that need a live model server are not part of the default run. See [TESTING.md](TESTING.md).

## Branches and parallel work

- `main` is the integration branch and stays releasable once software exists.
- Use short-lived `feat/<topic>`, `fix/<topic>`, `docs/<topic>` or `chore/<topic>` branches, each with one purpose.
- Use a separate Git worktree for parallel tasks. Do not share a working tree between active branches.
- Create `release/vX.Y` only when a supported release line needs backports. Do not keep an idle release branch.
- Tag published versions as `vX.Y.Z`. Never move a published tag.

Example from the repository root:

```sh
git fetch origin
git switch main
git pull --ff-only
git worktree add .worktrees/issue-123 -b fix/issue-123 main
git worktree list
```

Run checks and commit inside `.worktrees/issue-123`. After the pull request is merged and the worktree has no uncommitted changes:

```sh
git worktree remove .worktrees/issue-123
git branch -d fix/issue-123
git worktree prune
```

The `.worktrees/` directory is ignored. Keep worktrees inside this repository so branches and environments do not cross into the sibling projects. Use `git status` before switching or removing a worktree.

## Commits

- Follow [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) as set out in [CONTRIBUTING.md](../CONTRIBUTING.md). Pull request titles use the same format because pull requests are squash-merged into `main`.
- Contributors commit with their own identity.
- The maintainer commits with the `Lourdhu02` identity only. Before committing, check both:

  ```sh
  git var GIT_AUTHOR_IDENT
  git var GIT_COMMITTER_IDENT
  ```

  Set the identity in this repository's local config if needed. Never rely on the machine's global Git author, and never change global Git configuration for this project.

## What must never be committed

- Credentials, API keys or endpoint URLs that include tokens. `.env` files are ignored.
- Model weights or quant files, with or without the rights to them. Link to them instead.
- Private prompts or datasets, and any employer material.
- Fingerprints or results for a model whose licence does not allow it. See [MODEL-LICENSING.md](MODEL-LICENSING.md).

## Pull requests and `main`

A change has a clear problem, a focused diff, relevant tests and updated documentation. Prefer a small follow-up pull request to unrelated cleanup. Do not merge with failing checks.

When the repository is on GitHub, configure a ruleset for `main`: require pull requests, squash merge only, no force pushes, no deletion, and required status checks once the CI jobs run real checks. A solo maintainer cannot get a second reviewer, so the maintainer reviews their own pull request against the template before merging. Restrict `v*` tags to the maintainer.

## Backports

Fix `main` first. If a supported release line also needs the fix, cherry-pick the reviewed commit onto a branch from `release/vX.Y`, run that line's checks and open a separate backport pull request. Record any behaviour differences. Do not merge one release branch into another.
