# LLM Quantization Quality

**Role:** your own LLM project, for stars and visibility.
**Size:** about 70 hours for the first version.
**Schedule:** 2-hour test in week 38, build weeks 39-48, launch week 49.

## What it is

Open models are distributed in compressed forms called quants, in several competing formats (GGUF, NVFP4, AWQ, AutoRound, EXL3, MLX). Everyone publishes how fast each one runs. Few publish how much quality each one loses, and nobody publishes it across formats for large models.

This project measures that loss against the full-precision model and publishes the tables, with a command-line tool (`quantkld`) that lets anyone check their own quant.

## How it works

1. You load the full-precision model on your Sparks and record its token probabilities on a fixed set of prompts. That record is the reference fingerprint.
2. You publish the fingerprint, which is small (tens of megabytes).
3. Anyone runs the tool against their own quant on vLLM, SGLang or TensorRT-LLM, and on llama.cpp's server if the experimental mode passes the test. It sends the same token ids and compares the probabilities with the fingerprint.

## Why you

- Measuring loss needs the full-precision model loaded. One Spark holds that in BF16 for mid-size models (27-35B); two hold 100B-class models in FP8, which most people cannot load at all.
- The only tool with the same design, quantgap, stops at about 32B and has no live-server results.
- The results feed the Local Coding Agent Diagnostics table, and each project links to the other.

## Step 0: test first (2 hours, week 38)

- [ ] vLLM: request `prompt_logprobs` for a token-id prompt; check the count returned and that keys are token ids.
- [ ] SGLang: native `/generate` with `token_ids_logprob_rows`; check it returns a value for every named id.
- [ ] llama.cpp server: per-position mode (one request per position, `n_probs`) on three GGUF quants; check the ranking matches `llama-perplexity --kl-divergence`.
- [ ] Record the reference twice and measure the noise floor.
- [ ] Decide: if neither vLLM nor SGLang returns usable prompt logprobs, stop and build one of the alternatives below. If llama.cpp per-position mode fails, drop GGUF from v0.1.

## First version checklist (about 70 hours)

- [ ] The `quantkld` command with adapters for vLLM, SGLang and TensorRT-LLM, plus experimental llama.cpp per-position mode.
- [ ] Scoring against a reference fingerprint: top-k KLD with a tail bucket, top-1 agreement, perplexity ratio, noise floor.
- [ ] A versioned prompt set, `core-1`: code, chat, tool-call JSON and long documents, about 60,000 scored positions.
- [ ] Reference fingerprints for about six models, at least one 100B-class.
- [ ] About 60 measured quants across FP8, NVFP4, AWQ, GPTQ, AutoRound and GGUF.
- [ ] A static results page.
- [ ] Submissions by pull request, validated in CI.
- [ ] README with the results table at the top.

The published tables are the draw. Four small tools have tried the idea without large tables: quantpicker (8 stars), servseal (1), quantgap (1) and Quantdiff (0).

## How many stars to expect

300 to 2,000. It sits between a speed benchmark with about 800 stars and a "which model fits" tool with 6.9k. quantgap now competes for the same idea, so the low end is more likely unless the tables are clearly larger.

## Risks

- Only three servers return prompt-token logprobs; GGUF depends on an untested per-position mode, and MLX and EXL3 cannot be measured through servers yet.
- quantgap or sparkDash may add live-server support and large models first.
- Servers return a limited number of alternatives, so the metric is a lower bound on full KLD.
- Run-to-run noise may hide differences between 8-bit quants.
- A small difference in token probabilities does not prove equal quality on real tasks.
- The tables must stay large and current to be worth visiting.

## Alternatives if the test fails

| Idea | For | Against |
|---|---|---|
| Audio skill for coding agents | Video skills by single authors reached 17,000 to 24,000 stars. No audio skill above about 700 was found; one music skill has 778. Estimated 15-25% chance of passing 1,000 stars. | Demand is assumed from video. A second lottery ticket of the same kind as project 02. |
| Desktop workbench for LLM training data | Closest match to your skills. Argilla is winding down; Lilac, AI Sheets and Transformer Lab are archived. | About 20 similar attempts, none above 120 stars. |
| Successor to TagGUI | Same technology as Lannotex. The 1,400-star leader is abandoned and users ask for a maintained fork. | Every tool in the niche sits at or below about 2,000 stars. |

## Changes after research, 18 December 2026

Evidence for every change is in [docs/research/](docs/research/README.md).

### The plain picture

- **The idea is no longer new.** quantgap (created 10 November 2026) publishes small reference packs that anyone scores a quant against without the reference weights, with a leaderboard. [V] https://github.com/saqlain2204/quantgap, [competitors.md](docs/research/competitors.md)
- **The method is feasible through server APIs, but not through "any" server.** Only vLLM, SGLang and TensorRT-LLM return prompt-token logprobs. [V] [technical-server-logprobs.md](docs/research/technical-server-logprobs.md)
- **The data gap still holds.** Nobody publishes 100B-class references or cross-format tables measured on live servers. [I] [competitors.md](docs/research/competitors.md)

### Options

| Option | Effort | Outcome |
|---|---|---|
| A. Proceed, positioned on data: 100B-class references from the Sparks, live-server measurement, cross-format tables, and credit to quantgap | About 70 hours as planned | Own project and tables; competes with quantgap for attention |
| B. Contribute to quantgap: publish 100B-class packs and live vLLM results into its leaderboard | About 20 to 30 hours [I] | Faster, less risk, fewer stars for this account |
| C. Stop and build an alternative | As in the table above | Loses the Spark advantage |

**Decided: A** (2026-12-19), with a check at the week-38 test: if quantgap has by then added live-server results for large models, switch to B.

### Changes made

| Change | Why | Evidence |
|---|---|---|
| "Any OpenAI-compatible endpoint" replaced by vLLM, SGLang, TensorRT-LLM and experimental llama.cpp per-position mode | Other servers return generated-token logprobs only | [technical-server-logprobs.md](docs/research/technical-server-logprobs.md), [ADR 0009](docs/adr/0009-supported-servers-v0-1.md) |
| Step 0 rewritten around prompt logprobs, the per-position mode and the noise floor | The old test asked whether servers return logprobs at all; the question is now which return prompt logprobs and whether the fallback works | Same |
| EXL3 and MLX moved out of v0.1 results | No server path with prompt logprobs | Same |
| Metric set: top-k KLD with a tail bucket, plus top-1, PPL ratio, coverage | Used across llama.cpp, exllamav3, quantgap, localbench; lower bound is provable | [technical-metrics.md](docs/research/technical-metrics.md), [ADR 0007](docs/adr/0007-top-k-kld-metric.md) |
| Fingerprint as Parquet plus JSON manifest, about 31 MB | Size and safety | [technical-fingerprint-files.md](docs/research/technical-fingerprint-files.md), [ADR 0008](docs/adr/0008-fingerprint-file-format.md) |
| Package and command name `quantkld` | Free on PyPI; `quantdiff` and `quantgap` are taken | [launch-and-community.md](docs/research/launch-and-community.md), [ADR 0010](docs/adr/0010-package-name-quantkld.md) |
| Prompt set sized: 188 prompts, about 60,000 positions | Comparable tools use 80,000 to 250,000 tokens; keeps files small | [prompt-set-spec.md](docs/specs/prompt-set-spec.md) |
| At least one 100B-class reference required | That is the gap quantgap leaves | [competitors.md](docs/research/competitors.md) |
| "Two Sparks hold BF16 of 100B-class" changed to FP8 | 120B in BF16 is about 240 GB of weights against 256 GB of memory | [claims-check.md](docs/research/claims-check.md) |
| Risk "loses about half the signal" replaced | servseal's figure is about a different case; vLLM can return the full vocabulary | [claims-check.md](docs/research/claims-check.md) |
| Competitor risk added; tools that tried the idea now four | quantgap and Quantdiff found | [competitors.md](docs/research/competitors.md) |
| Speed benchmark "796 stars" changed to "about 800" | Most likely llama-benchy at 797; identification unconfirmed | [claims-check.md](docs/research/claims-check.md) |
| Alternatives table: one music skill at 778 noted | Found while checking the audio-skill claim | [claims-check.md](docs/research/claims-check.md#off-topic-items) |
| "What it is" now says few publish quant loss, and none across formats for large models | localbench, Unsloth and quantgap publish some | [competitors.md](docs/research/competitors.md) |
