# Contributing

This project is pre-release. The v0.1 code exists but has not been run against real servers yet, so the most useful help right now is evidence about inference servers, `quantkld probe` reports from your own server and review of the draft documents. Read [PLAN.md](PLAN.md) and [ROADMAP.md](ROADMAP.md) first.

## Ways to help before code exists

- **Server reports.** Research read each server's source ([docs/research/technical-server-logprobs.md](docs/research/technical-server-logprobs.md)). If you run vLLM, SGLang, TensorRT-LLM or llama.cpp's server, post in Discussions what it actually returns: server version, the maximum number of alternatives, whether prompt-token logprobs are available, and whether keys are token ids. This feeds the week-38 test.
- **Draft review.** Comment on the [specs](docs/specs/README.md) and the open questions in [docs/METHODOLOGY.md](docs/METHODOLOGY.md), [docs/FINGERPRINT-FORMAT.md](docs/FINGERPRINT-FORMAT.md) and [docs/RESULTS.md](docs/RESULTS.md).
- **Quant formats.** Use the quant format issue form to say which format and server you want measured.

## Issues first

- **Bugs:** a minimal public reproducer, expected and actual results, server name and version. Never include API keys, private prompts or private datasets.
- **Features:** open an issue and wait for `status/accepted` before writing code. Pull requests for features without an accepted issue may be closed.
- **Changes to the fingerprint format, prompt set or scoring:** these need an ADR in [docs/adr/](docs/adr/README.md) because they change which results are comparable.
- **Security:** follow [SECURITY.md](SECURITY.md), not a public issue.

## Good first issues

Issues labelled `good first issue` are small, have a clear done condition and are reviewed with extra explanation. Comment on the issue to say you are taking it; if there is no pull request after 14 days, it may be offered to someone else. Ask questions in the issue rather than guessing.

## Submitting a pull request

1. Set up as described in [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md). Work on a short-lived branch from current `main`.
2. Keep one problem per pull request. Add a regression test for every bug fix, as listed in [docs/TESTING.md](docs/TESTING.md).
3. Run the local checks; CI runs the same ones.
4. Update the documentation and add a line under `Unreleased` in [CHANGELOG.md](CHANGELOG.md) when users will notice the change.
5. Fill in the pull request template and link the issue.
6. Respond to review with new commits. Pull requests are squash-merged, so you do not need to tidy history.

## Commit messages and pull request titles

Use [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/). The pull request title becomes the squash commit, so it must follow the format.

```text
<type>(<optional scope>): <summary>
```

Types: `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `build`, `ci`, `chore`. Scopes match the area labels: `fingerprint`, `formats`, `servers`, `comparison`, `results`. Mark breaking changes with `!` after the type and a `BREAKING CHANGE:` footer.

## Claims about results

- Do not present a probability difference as a measure of task quality without independent validation.
- Do not add a number to the tables, README or release notes unless it can be reproduced with a published fingerprint, prompt-set version and tool version. See [docs/RESULTS.md](docs/RESULTS.md).
- Research notes in [RESEARCH.md](RESEARCH.md) contain unverified claims. Check a claim before relying on it.

## What you may submit

Contributions are accepted under the repository's [Apache-2.0 licence](LICENSE), as section 5 of that licence describes. There is no contributor licence agreement and no sign-off requirement.

Only submit material you have the right to share. Never submit credentials, model weights or quant files, private datasets, or material from an employer. Fingerprints and results must respect each model's licence; see [docs/MODEL-LICENSING.md](docs/MODEL-LICENSING.md).

## Review

Targets, not guarantees, for a solo maintainer:

| Item | Target |
|---|---|
| First response on a new issue | 7 days |
| First review of a pull request | 14 days |
| Reply after you update a pull request | 7 days |

Reviews check scope against the roadmap, correctness, tests, compatibility of fingerprints and results, and documentation. The maintainer may close proposals that do not fit the plan and will explain why. See [docs/MAINTAINING.md](docs/MAINTAINING.md) for how triage works.

Everyone taking part follows the [Code of Conduct](CODE_OF_CONDUCT.md).
