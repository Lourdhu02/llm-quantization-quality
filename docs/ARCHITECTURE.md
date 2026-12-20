# Architecture

**Status: Implemented in 0.1.0.dev0, not yet validated against real servers.** The design from [PLAN.md](../PLAN.md), updated with [docs/research/](research/README.md) on 18 December 2026. It will be revised again by ADR after the week-38 test.

## Goal

Let anyone measure a quant's quality loss on their own hardware, without loading the full-precision weights, by comparing its token probabilities on fixed text with a small published record from the full-precision model.

## Components

```text
                maintainer's Spark machines                       anyone's hardware
 +-----------------------------------------------+      +------------------------------------+
 | full-precision model on vLLM or SGLang         |      | quant on a supported server        |
 |                     |                          |      |                 |                  |
 |              reference recorder                |      |   comparison client  <- prompt set |
 |                     |                          |      |                 |                  |
 +---------------------|--------------------------+      +-----------------|------------------+
                       v                                                   v
               fingerprint store  ----------- published fingerprint --->  scoring
                                                                           |
                                                                           v
                                                                 report -> results tables
```

### Prompt set

A fixed, versioned set in four groups: code, chat, tool-call JSON and long documents. `core-1` has 188 prompts and about 60,000 scored positions ([prompt-set spec](specs/prompt-set-spec.md)). Every fingerprint and result names the prompt-set version.

### Reference recorder

Runs the prompt set against the full-precision model, applies the chat template once, and stores token ids, score masks and the top 64 or more alternatives per position. It also records a noise floor from a second run. It talks to a server through the same adapters as the comparison client. One Spark holds a BF16 27-35B model; for 100B-class models the reference is FP8 on two Sparks unless BF16 fits with its KV cache. [I]

### Fingerprint store

Published fingerprints, one per model, revision and prompt-set version: a JSON manifest plus Parquet files, about 15 to 50 MB, hosted as Hugging Face datasets or GitHub release assets ([ADR 0008](adr/0008-fingerprint-file-format.md)). This repository holds only the index. Versioned separately from the tool ([ADR 0003](adr/0003-versioned-fingerprint-format.md)).

### Server adapters

One adapter per server family. Research found that only vLLM, SGLang and TensorRT-LLM return prompt-token logprobs through their APIs; llama.cpp's server needs a per-position mode ([technical-server-logprobs.md](research/technical-server-logprobs.md)). v0.1 supports `vllm`, `sglang` and `trtllm` in prompt mode, and `llamacpp` in experimental per-position mode ([ADR 0009](adr/0009-supported-servers-v0-1.md), [adapter contract](specs/server-adapter-contract.md)).

### Comparison client

The `quantkld` command ([CLI spec](specs/cli-spec.md), [ADR 0010](adr/0010-package-name-quantkld.md)). It loads a fingerprint, checks its integrity, prompt set and the server's tokenizer, sends the fingerprint's token ids through an adapter and passes both sets of probabilities to scoring.

### Scoring

Top-k KL divergence with a tail bucket, a lower bound on full KLD, plus KLD p99, top-1 agreement, perplexity ratio and coverage, with bootstrap intervals and valid-run checks ([comparison spec](specs/comparison-spec.md), [ADR 0007](adr/0007-top-k-kld-metric.md)).

### Report

A JSON result file per run with the metadata in [RESULTS.md](RESULTS.md), and a short summary. Result files are submitted by pull request, validated in CI and rendered into the README table and a static page. Results also feed Local Coding Agent Diagnostics ([ADR 0005](adr/0005-results-feed-coding-agent-diagnostics.md)).

## Folders and modules

Code folders hold the `quantkld` package; data folders keep a README that states their rules.

| Folder | Component | Spec |
|---|---|---|
| [src/quantkld/promptset/](../src/quantkld/promptset/) | Prompt-set loading and SHA-256 over canonical JSON | [prompt-set-spec.md](specs/prompt-set-spec.md) |
| [src/quantkld/servers/](../src/quantkld/servers/) | HTTP client, one adapter per server, capability probe | [server-adapter-contract.md](specs/server-adapter-contract.md) |
| [src/quantkld/recorder/](../src/quantkld/recorder/) | Reference recorder and noise floor | [comparison-spec.md](specs/comparison-spec.md) |
| [src/quantkld/fingerprint/](../src/quantkld/fingerprint/) | Fingerprint read, write and verify; index and fetch | [FINGERPRINT-FORMAT.md](FINGERPRINT-FORMAT.md) |
| [src/quantkld/compare/](../src/quantkld/compare/) | Per-position metrics, aggregation, valid-run checks, resumable runs | [comparison-spec.md](specs/comparison-spec.md) |
| [src/quantkld/report/](../src/quantkld/report/) | Result files, validation, tables, static page | [RESULTS.md](RESULTS.md) |
| [src/quantkld/cli/](../src/quantkld/cli/) | The `quantkld` command | [cli-spec.md](specs/cli-spec.md) |
| [prompts/](../prompts/README.md) | Published prompt sets | [prompt-set-spec.md](specs/prompt-set-spec.md) |
| [fingerprints/](../fingerprints/README.md) | Fingerprint index and cards, not the files | [FINGERPRINT-FORMAT.md](FINGERPRINT-FORMAT.md) |
| [results/](../results/README.md) | Submitted result files | [RESULTS.md](RESULTS.md) |
| [schemas/](../schemas/README.md) | Result and manifest schemas | [RESULTS.md](RESULTS.md) |
| [site/](../site/README.md) | Generated static results page | [RESULTS.md](RESULTS.md) |
| [tests/](../tests/) | Unit, integration and fixtures | [TESTING.md](TESTING.md) |
| [examples/](../examples/README.md) | Walkthroughs | [cli-spec.md](specs/cli-spec.md) |
| [scripts/](../scripts/README.md) | Maintainer helpers | [MAINTAINING.md](MAINTAINING.md) |

Shared modules at the package root: `errors.py` (exit codes and error types), `checksums.py`, `jsonfields.py` (typed reading of untrusted JSON) and `cache.py` (cache location, `QUANTKLD_CACHE` overrides it).

Dependency direction: `cli` uses every other module. `recorder` uses `servers`, `fingerprint`, `promptset` and, for the noise floor, `compare`. `compare` uses `servers` and `fingerprint`. `report` uses `compare` and `fingerprint`. `servers` depends only on the shared modules. Runtime dependencies are `httpx` and `pyarrow` (14.0.1 or later).

## How a comparison runs

1. Load the fingerprint: check the manifest against its published SHA-256, the format version, every file's size and SHA-256, the Parquet schemas (no extension types) and the row counts, then the records themselves.
2. Check the server's tokenizer on the fingerprint's probe text where the server has a tokenize endpoint; a different result stops the run with exit code 4.
3. Send each prompt's token ids through the adapter, one request per prompt (prompt mode) or per scored position (per-position mode), with `--concurrency` requests in flight. Each prompt's reply is cached, so an interrupted run resumes.
4. Score every position, aggregate per group and overall, apply the valid-run checks and write the result file.

## Trust boundaries

- Fingerprints and result files are untrusted input. They are data only and never executed or unpickled. Parquet readers need PyArrow 14.0.1 or later because of CVE-2023-47248 ([technical-fingerprint-files.md](research/technical-fingerprint-files.md)). See [SECURITY.md](../SECURITY.md).
- Endpoints are chosen by the user and receive every prompt. API keys come from the environment and never reach reports.

## Questions closed by research

- **Prompt or generated tokens?** Prompt tokens, teacher forced. Generated-token comparison diverges after the first different token ([technical-server-logprobs.md](research/technical-server-logprobs.md)).
- **Tokenizer and chat template mismatch?** The fingerprint stores token ids with the template already applied; the client sends ids and checks the server's tokenizer on a probe text ([technical-formats-and-tokenizers.md](research/technical-formats-and-tokenizers.md)).
- **Where are fingerprints hosted?** Outside Git, as Hugging Face datasets or release assets; the index lives in [fingerprints/](../fingerprints/README.md).

## Open questions

- Does llama.cpp per-position mode match prompt mode on the same GGUF? (week-38 test)
- Do vLLM, SGLang and TensorRT-LLM give the same quant the same numbers within the noise floor? (week-38 test)
- Should a later version add optional local backends for MLX and EXL3, given ADR 0004's rule against loading model files?
