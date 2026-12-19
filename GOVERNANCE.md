# Governance

LLM Quantization Quality is an independent project maintained through the personal GitHub account [@Lourdhu02](https://github.com/Lourdhu02). No employer or company controls its roadmap, releases, published results or contributor access.

## Model

There is one maintainer, listed in [MAINTAINERS.md](MAINTAINERS.md). The maintainer sets scope, merges pull requests, publishes releases and decides what goes into the results tables. Anyone can propose changes through issues, Discussions and pull requests.

## How decisions are made

- Routine changes are decided in the issue or pull request, with the reason written down.
- Decisions that change the fingerprint format, prompt set, scoring method, supported servers or results policy are recorded as Architecture Decision Records in [docs/adr/](docs/adr/README.md). An ADR is open for comment for at least 7 days before it is accepted, unless it fixes a security problem.
- [PLAN.md](PLAN.md) is a starting point. Evidence from the week-38 test and from users can change it; the change is recorded in an ADR.

## Who decides whether a result is published

The maintainer. A submitted result is published only if it meets [docs/RESULTS.md](docs/RESULTS.md): complete metadata, a passing CI validation, a model licence that allows publication, and the reproduction rule. The maintainer can decline, label or retract a result and must give the reason in the pull request or issue. Submitters can ask for a decision to be reconsidered by opening an issue with new evidence.

## From contributor to maintainer

1. **Contributor:** anyone with a merged pull request, a published result or a useful server report. Credited in release notes and [CONTRIBUTORS.md](CONTRIBUTORS.md).
2. **Triager:** after regular, careful participation over about three months, the maintainer may offer the GitHub triage role, which allows labelling and closing issues.
3. **Maintainer:** after a record of reviews and merged work across at least one release, the maintainer may offer write access for named areas. The scope and permissions are added to [MAINTAINERS.md](MAINTAINERS.md) before access is granted.

Repository ownership stays with the personal account unless a governance change is recorded here and announced.

## Continuity

- If the maintainer expects to be away for more than a month, a notice goes at the top of the README and in a pinned issue, with the expected return date.
- If there is no maintainer activity for six months, the project should be treated as unmaintained. The Apache-2.0 licence allows anyone to fork and continue it.
- Published fingerprints, prompt sets and results stay available under their stated licences so that existing comparisons remain reproducible.

## Archiving

The project is archived if the week-38 test fails (see the stop rule in [ROADMAP.md](ROADMAP.md)) or if the maintainer can no longer keep the tables current. Before archiving, the maintainer publishes a final status notice in the README with known issues, the last valid fingerprint and prompt-set versions, and any known forks. An archived project is never described as maintained.
