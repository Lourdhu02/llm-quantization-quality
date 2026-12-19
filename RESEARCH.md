# LLM Quantization Quality: research summary

First collected 16 December 2026; checked and extended on 18 December 2026. Full evidence, method and sources are in [docs/research/](docs/research/README.md). Marks: `[V]` page or source opened and read, `[S]` search summary only, `[W]` weak source, `[I]` inference.

## Feasibility through server APIs

- Teacher-forced comparison needs logprobs for prompt tokens. Only vLLM (`prompt_logprobs`), SGLang (native `/generate`) and TensorRT-LLM (`echo`, PyTorch backend) return them. [V] [technical-server-logprobs.md](docs/research/technical-server-logprobs.md)
- llama.cpp's server rejects `echo`; Ollama, the mlx-lm server, TabbyAPI and LM Studio return logprobs for generated tokens only. [V] same file
- vLLM returns 20 alternatives by default and the full vocabulary with `--max-logprobs -1`; TensorRT-LLM up to 100; SGLang up to the vocabulary and can score named ids per position. [V] same file
- GGUF can still be measured through llama.cpp's server one position per request; untested. MLX and EXL3 have no server path in v0.1. [I]

## Method

- KL divergence from the reference, with top-token agreement beside it, is the common metric in llama.cpp, exllamav3, quantgap, localbench and NVIDIA's new script. [V] [technical-metrics.md](docs/research/technical-metrics.md)
- Top-k KLD with a tail bucket is a lower bound on full KLD. The "about half the signal" figure from servseal describes a different case. [V] same file
- Send token ids with the template already applied, and check the server's tokenizer, to avoid template and tokenizer mismatches. [I] [technical-formats-and-tokenizers.md](docs/research/technical-formats-and-tokenizers.md)
- Inference is not batch-invariant by default; every fingerprint needs a measured noise floor. [V] [technical-determinism.md](docs/research/technical-determinism.md)
- A fingerprint of about 60,000 positions and 64 alternatives is about 31 MB as Parquet plus a JSON manifest. [I] [technical-fingerprint-files.md](docs/research/technical-fingerprint-files.md)
- Apache-2.0 and MIT models raise no output question; Gemma, Llama and Nemotron terms allow publishing outputs with notices. [V] [technical-licensing.md](docs/research/technical-licensing.md)

## Competitors

- **quantgap** (1 star, Apache-2.0, created 10 November 2026) already implements published reference "packs" scored without the reference weights, up to about 32B, with a leaderboard. [V] https://github.com/saqlain2204/quantgap
- **sparkDash** quality bench v2 (1,004 stars) measures logprob fidelity on DGX Spark through vLLM. [V] https://github.com/MiaAI-Lab/sparkDash
- localbench and Unsloth publish GGUF KLD tables; exllamav3 `qbench` is a local cross-format harness. [V] [competitors.md](docs/research/competitors.md)
- The idea gap no longer holds. The data gap still holds: no published 100B-class references and no cross-format tables measured on live servers. [I] same file

## Demand

- llmfit (41,504 stars) and whichllm (6,935) apply fixed per-format penalties instead of measuring quant loss. [V] [claims-check.md](docs/research/claims-check.md)
- A DGX Spark forum thread collects quant evaluations, and NVFP4 against AutoRound debates rest on opinion. [V] https://forums.developer.nvidia.com/t/collecting-eval-results-for-spark-sized-quants-of-models/366314
- The NVFP4 quality issues cited before are in eugr/spark-vllm-docker, not NVIDIA's playbooks. [V] https://github.com/eugr/spark-vllm-docker/issues/125

## Launch

- Quant posts that did well on r/LocalLLaMA led with a table and a one-line goal; the subreddit limits self-promotion to about 1 in 10 posts. [V][S] [launch-and-community.md](docs/research/launch-and-community.md)
- Package and command name `quantkld` is free on PyPI and unused on GitHub. [V] same file

## Off-topic material

The earlier "Evidence for the alternatives" section supports PLAN's fallback projects, not this one. It was checked and moved to [claims-check.md](docs/research/claims-check.md#off-topic-items).

## Could not verify

- How each server behaves live; the week-38 test does that.
- Whether localbench is paid; the exact project behind "796 stars"; Reddit rules pages live; NVIDIA's terms on publishing DGX Spark benchmarks.
