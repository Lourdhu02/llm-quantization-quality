# LLM Quantization Quality

Measure how much quality a quantised open model loses against its full-precision original, and publish the tables.

![Licence: Apache-2.0](https://img.shields.io/badge/licence-Apache--2.0-blue)

> **Status: pre-release, planning.** There is no code or release yet. Research on 18 December 2026 found that vLLM, SGLang and TensorRT-LLM return the probabilities the method needs. The next step is a 2-hour test that confirms this on real servers (see [ROADMAP.md](ROADMAP.md)). If it fails, this project stops.

## The problem

Open models are distributed as quants in several competing formats: GGUF, NVFP4, AWQ, AutoRound, EXL3 and MLX. Speed numbers for each are easy to find. Measured quality loss is not, especially across formats and for large models.

- llmfit and whichllm apply a fixed penalty per quant format instead of measuring the file. [V] ([llmfit](https://github.com/AlexsJones/llmfit/blob/HEAD/docs/how-it-works.md), [whichllm](https://github.com/Andyyyy64/whichllm))
- A llama.cpp discussion (#16578) includes requests for accuracy alongside speed. [V] ([discussion](https://github.com/ggml-org/llama.cpp/discussions/16578))
- NVFP4 against AutoRound INT4 on DGX Spark is argued from opinion, not measurement. [V] ([forum thread](https://forums.developer.nvidia.com/t/collecting-eval-results-for-spark-sized-quants-of-models/366314))
- Published KL divergence tables exist for GGUF (localbench, Unsloth) and small models (quantgap). No open tables compare formats for 100B-class models. [V][I] See [competitors](docs/research/competitors.md) and [RESEARCH.md](RESEARCH.md).

Marks: `[V]` page opened, `[S]` search summary only, `[I]` inference.

## What v0.1 will do

Planned for the first version (about 70 hours, weeks 39 to 48):

- Record the full-precision model's token probabilities on a fixed, versioned prompt set (code, chat, tool-call JSON and long documents). That record is the reference fingerprint.
- Publish the fingerprint, which is small, so anyone can compare a quant on their own hardware without loading the reference weights.
- A command-line tool, `quantkld`, that sends the fingerprint's tokens to your server and scores the returned probabilities. Supported: vLLM, SGLang and TensorRT-LLM; llama.cpp's server if an experimental mode passes testing.
- Reference fingerprints for about six models, including at least one 100B-class model, and about 60 measured quants across FP8, NVFP4, AWQ, GPTQ, AutoRound and GGUF. EXL3 and MLX wait until a server returns the probabilities needed.
- A static results page, with the results table at the top of this README.
- Result submissions by pull request, validated in CI.

A small difference in token probabilities does not prove equal quality on real tasks. The tables will say so.

## Planned usage

Planned, not built. You start your quant on a supported server, then point the tool at that server and at a published fingerprint. The tool sends the same tokens, compares the returned probabilities with the fingerprint and writes a result file you can submit to the tables. The draft commands are in the [CLI spec](docs/specs/cli-spec.md) and the method in [docs/METHODOLOGY.md](docs/METHODOLOGY.md).

Planned example, not built: `quantkld compare --fingerprint qwen3-32b@core-1 --server vllm --base-url http://localhost:8000/v1 --model my-quant`

## How to help now

- Tell us what logprobs your server returns. Research read the source of vLLM, SGLang, TensorRT-LLM, llama.cpp's server, Ollama, the mlx-lm server, TabbyAPI and LM Studio ([findings](docs/research/technical-server-logprobs.md)); live reports from those servers are welcome in [Discussions](https://github.com/Lourdhu02/llm-quantization-quality/discussions), with server version, how many alternatives it returns and whether prompt-token logprobs are available.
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
