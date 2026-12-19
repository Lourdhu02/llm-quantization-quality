# 0010. Package and command name: quantkld

- Status: Accepted (2026-12-19)
- Date: 2026-12-18
- Deciders: Lourdhu02
- Supersedes: none

## Context

[RELEASES.md](../RELEASES.md) noted that no PyPI name was reserved. The repository name is too long to type as a command. Research ([launch-and-community.md](../research/launch-and-community.md#package-and-command-name)) checked candidates on 18 December 2026:

- `quantkld` and `quant-kld`: not found on PyPI; no GitHub repository uses the name. [V]
- `quantdiff` and `quantgap`: taken by competing tools. [V]
- `quantprobe`: taken; a 92-star repository uses it. [V]

## Decision

- PyPI distribution name, import package and command: `quantkld`.
- Source lives in `src/quantkld/`.
- The repository keeps the name `llm-quantization-quality`.

## Consequences

- The maintainer registers the name with the first release candidate through trusted publishing, as [RELEASES.md](../RELEASES.md) describes.
- If the name is taken before then, a new ADR picks from the free names listed in the research file.

## Alternatives considered

- `quantfingerprint`: free, but long.
- `quantref`: free; five small repositories use the name.
- `kldiff`: free, but does not say "quant".
