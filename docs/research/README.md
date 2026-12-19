# Research

Checked on 18 December 2026. This folder holds the evidence behind [PLAN.md](../../PLAN.md), the specs in [docs/specs/](../specs/README.md) and the ADRs in [docs/adr/](../adr/README.md). [RESEARCH.md](../../RESEARCH.md) is the short summary.

## Files

| File | Question it answers |
|---|---|
| [technical-server-logprobs.md](technical-server-logprobs.md) | Which servers return enough probability information, and for prompt tokens or only generated tokens |
| [technical-metrics.md](technical-metrics.md) | How llama.cpp and others measure quant loss, and which metrics the literature uses |
| [technical-formats-and-tokenizers.md](technical-formats-and-tokenizers.md) | Tokenizer and chat template mismatches across quant formats and servers |
| [technical-determinism.md](technical-determinism.md) | Run-to-run noise, batch invariance and the noise floor |
| [technical-fingerprint-files.md](technical-fingerprint-files.md) | Safe file formats for published fingerprints and their size |
| [technical-licensing.md](technical-licensing.md) | Model licence terms that affect publishing derived logprob data |
| [claims-check.md](claims-check.md) | Every claim in the earlier RESEARCH.md and PLAN.md, checked against its source |
| [competitors.md](competitors.md) | Tools and publishers that already measure quant loss, and whether the gap holds |
| [launch-and-community.md](launch-and-community.md) | Where quant users gather, their promotion rules, how similar tools launched, and the package name |

## Method

- Server behaviour was read from each server's source code or documentation at the version or commit named in the file, not from blog posts. No server was run for this research; the week-38 test does that.
- GitHub star counts, licences and last-push dates come from the GitHub API on 18 December 2026.
- Where a site blocked fetching (Reddit, the Reddit help centre), the finding is marked `[S]` or `[W]` and the gap is listed under "Could not verify".
- Numbers are copied, never estimated, unless marked `[I]` with the working shown.

## Evidence marks

| Mark | Meaning |
|---|---|
| `[V]` | Page, source file or API response opened and read |
| `[S]` | Seen only in a search summary |
| `[W]` | Weak source: vendor blog, aggregator or mirror |
| `[I]` | Inference from the evidence, not a sourced fact |

Every factual line carries a mark, and `[V]`, `[S]` and `[W]` lines carry a URL.

## Status

Research does not replace the week-38 test. Server source code shows what a server is meant to return; only a live request shows what it does return. Findings here move the test's focus from "do servers return logprobs" to "do the three servers that return prompt logprobs agree, and does the per-position fallback work on llama.cpp's server".
