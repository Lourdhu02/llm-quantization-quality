# LLM Quantization Quality

Measure how much quality a quantised open model loses against its full-precision original, and publish the tables.

![Licence: Apache-2.0](https://img.shields.io/badge/licence-Apache--2.0-blue)

> **Status: v0.1 code implemented, not yet validated against real servers.** The `quantkld` command, the fingerprint files, the server adapters and the scoring exist and are tested with synthetic data and simulated server replies only. No reference fingerprint or result is published yet. Research on 18 December 2026 found that vLLM, SGLang and TensorRT-LLM return the probabilities the method needs; a 2-hour test on real servers confirms this next (see [ROADMAP.md](ROADMAP.md)). If it fails, this project stops.

## The problem

Open models are distributed as quants in several competing formats: GGUF, NVFP4, AWQ, AutoRound, EXL3 and MLX. Speed numbers for each are easy to find. Measured quality loss is not, especially across formats and for large models.

- llmfit and whichllm apply a fixed penalty per quant format instead of measuring the file. [V] ([llmfit](https://github.com/AlexsJones/llmfit/blob/HEAD/docs/how-it-works.md), [whichllm](https://github.com/Andyyyy64/whichllm))
- A llama.cpp discussion (#16578) includes requests for accuracy alongside speed. [V] ([discussion](https://github.com/ggml-org/llama.cpp/discussions/16578))
- NVFP4 against AutoRound INT4 on DGX Spark is argued from opinion, not measurement. [V] ([forum thread](https://forums.developer.nvidia.com/t/collecting-eval-results-for-spark-sized-quants-of-models/366314))
- Published KL divergence tables exist for GGUF (localbench, Unsloth) and small models (quantgap). No open tables compare formats for 100B-class models. [V][I] See [competitors](docs/research/competitors.md) and [RESEARCH.md](RESEARCH.md).

Marks: `[V]` page opened, `[S]` search summary only, `[I]` inference.

## What v0.1 does

Built (version 0.1.0.dev0, not released):

- `quantkld record` records the full-precision model's token probabilities on a versioned prompt set into a reference fingerprint: a JSON manifest plus Parquet files, every file checked by SHA-256 ([format](docs/FINGERPRINT-FORMAT.md)).
- `quantkld noise-floor` scores the reference server against its own fingerprint and stores the noise floor.
- `quantkld compare` sends the fingerprint's token ids to your server and scores the returned probabilities: top-k KLD with a tail bucket, KLD p99, top-1 agreement, perplexity ratio and coverage, with bootstrap intervals and the valid-run checks ([comparison spec](docs/specs/comparison-spec.md)).
- Adapters for vLLM, SGLang and TensorRT-LLM in prompt mode, and llama.cpp's server in an experimental per-position mode ([adapter contract](docs/specs/server-adapter-contract.md)).
- `quantkld probe`, `fingerprints list|fetch`, `validate` and `report` (Markdown table and static page from result files).

Still to come, and needing real runs: the `core-1` prompt set, reference fingerprints for about six models including at least one 100B-class model, about 60 measured quants across FP8, NVFP4, AWQ, GPTQ, AutoRound and GGUF, the published results page and the results table at the top of this README. EXL3 and MLX wait until a server returns the probabilities needed.

A small difference in token probabilities does not prove equal quality on real tasks. The tables will say so.

## Install

`quantkld` is not on PyPI yet. Install from source with [uv](https://docs.astral.sh/uv/) and Python 3.11 or later:

```sh
git clone https://github.com/Lourdhu02/llm-quantization-quality.git
cd llm-quantization-quality
uv sync
uv run quantkld --help
```

## Usage

Start your quant on a supported server, then check what the server returns:

```sh
uv run quantkld probe --base-url http://localhost:8000/v1 --model my-quant
```

Compare it with a fingerprint. No fingerprint is published yet, so `--fingerprint` takes a local fingerprint directory until the index lists one by id, such as `qwen3-32b@core-1`:

```sh
uv run quantkld compare --fingerprint ./qwen3-32b@core-1 \
  --server vllm --base-url http://localhost:8000/v1 --model my-quant \
  --quant-format AWQ --quant-source example-org/Qwen3-32B-AWQ@abc1234 \
  --hardware "1x RTX 4090, CUDA 12.8" --submitter your-github-handle --out "results/qwen3-32b@core-1/"
```

This writes one result file, prints a summary per prompt group and exits with code 0 for a valid run or 5 for a run that finished but is not valid. Other exit codes are in the [CLI spec](docs/specs/cli-spec.md#exit-codes). The server address and API key (read from the variable named by `--api-key-env`) are never written to the result.

Check a result file before submitting it, the same way CI does:

```sh
uv run quantkld validate "results/qwen3-32b@core-1/qwen3-32b__awq__qwen3-32b-awq__vllm__2026-12-20.json"
```

The maintainer records references with `quantkld record` and `quantkld noise-floor`; see the [CLI spec](docs/specs/cli-spec.md). [prompts/example-1/](prompts/example-1/README.md) is a tiny synthetic prompt set for trying the commands; it is never used for published numbers.

## How to help now

- Tell us what logprobs your server returns. Research read the source of vLLM, SGLang, TensorRT-LLM, llama.cpp's server, Ollama, the mlx-lm server, TabbyAPI and LM Studio ([findings](docs/research/technical-server-logprobs.md)); live reports from those servers are welcome in [Discussions](https://github.com/Lourdhu02/llm-quantization-quality/discussions), with server version, how many alternatives it returns and whether prompt-token logprobs are available.
- Try the tool against your own server with `quantkld probe` and report what it finds.
- Review the drafts: [specs](docs/specs/README.md), [fingerprint format](docs/FINGERPRINT-FORMAT.md), [methodology](docs/METHODOLOGY.md) and [results policy](docs/RESULTS.md). Each lists open questions.
- Request a quant format with the quant format issue form.

Read [CONTRIBUTING.md](CONTRIBUTING.md) first.

## Documentation

| Document | What it covers |
|---|---|
| [PLAN.md](PLAN.md) | Scope, schedule, risks and alternatives |
| [RESEARCH.md](RESEARCH.md) | Research summary; full evidence in [docs/research/](docs/research/README.md) |
| [ROADMAP.md](ROADMAP.md) | Milestones, the week-38 test and the stop rule |
| [docs/](docs/README.md) | Architecture, methodology, specs, formats, development, testing and releases |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to propose and submit work |
| [GOVERNANCE.md](GOVERNANCE.md) | How decisions are made and who publishes results |
| [SUPPORT.md](SUPPORT.md) | Where to ask questions |
| [SECURITY.md](SECURITY.md) | Reporting vulnerabilities |
| [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) | Community standards |

## Related work

[quantgap](https://github.com/saqlain2204/quantgap) uses the same idea of a small published reference for models up to about 32B. This project adds references for 100B-class models, measurement on live servers and cross-format tables. See [competitors](docs/research/competitors.md).

## Related project

Results will feed the Local Coding Agent Diagnostics table, a sibling project by the same maintainer, and each project will link to the other. See [ADR 0005](docs/adr/0005-results-feed-coding-agent-diagnostics.md).

## Citing

If you use the tool or the published tables, cite the project with [CITATION.cff](CITATION.cff). GitHub shows a "Cite this repository" button once the repository is public.

## Licence

[Apache-2.0](LICENSE). Copyright 2026 Lourdhu02. Maintained under the personal GitHub account [Lourdhu02](https://github.com/Lourdhu02), independent of any employer. Published fingerprints and results also follow each model's own licence; see [docs/MODEL-LICENSING.md](docs/MODEL-LICENSING.md).
