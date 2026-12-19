# Competitors and gaps

Checked on 18 December 2026. Stars, licences and last push from the GitHub API on that date unless marked otherwise.

## The gap as PLAN states it

An open tool plus published tables that compare quants in every main format against a published full-precision reference, measured through any server on any hardware.

## Survey

| Name | Stars | Licence | Last activity | What it does | What it misses | Mark |
|---|---|---|---|---|---|---|
| [quantgap](https://github.com/saqlain2204/quantgap) | 1 | Apache-2.0 | Created and last pushed 10 Nov 2026 | Published "packs": a reference model's top-32 logprobs on 160 fixed texts, about 20 MB, on the Hugging Face Hub. Anyone scores a quant against a pack locally (llama.cpp, Transformers, MLX) or through an OpenAI-compatible server with prompt logprobs. KLD lower bound, p99, top-1, PPL ratio, plus loop, script and JSON checks. Leaderboard by pull request | Models up to about 32B. Server backend tested only against a fake server. MLX backend not run. Sample results are GGUF on a 0.5B model. No adoption yet | [V] |
| [sparkDash](https://github.com/MiaAI-Lab/sparkDash) quality bench v2 | 1,004 | Apache-2.0 | 11 Dec 2026 | DGX Spark dashboard. Fidelity category: per-token logprobs via vLLM `prompt_logprobs` on about 34k tokens against a pinned reference run; noise floors; quant dashboard | vLLM or its own engine only; no published reference for others; no public cross-format tables found | [V] |
| [localbench](https://localbench.substack.com/p/gguf-benchmark-methodology) | n/a | n/a | Newest post April 2026 | GGUF KLD rankings against BF16 through `/v1/completions` with `echo` and 40 logprobs, about 250k tokens, per-model tables across uploaders | GGUF only; patched llama.cpp; harness and reference not released | [V] |
| [Unsloth Dynamic quants docs](https://unsloth.ai/docs/basics/unsloth-dynamic-2.0-ggufs) | 84,545 (unsloth repo) | Apache-2.0 (repo) | v3.1 in Nov 2026 | KLD and top-1 against BF16 and benchmarks for its own and others' GGUFs; v3.1 compares against EXL3 | Vendor-run; eval code not stated as published; no reference for others | [V] |
| [llama.cpp `llama-perplexity`](https://github.com/ggml-org/llama.cpp/tree/master/tools/perplexity) | 139,674 | MIT | 18 Dec 2026 | Full-vocabulary KLD, PPL ratio, top-token agreement for GGUF against saved base logits | GGUF only; base logits 11 to 37 GiB; user must run the base model | [V] |
| [exllamav3 `qbench.py`](https://github.com/turboderp-org/exllamav3/blob/master/eval/qbench.py) | 2,015 | MIT | 17 Dec 2026 | Full-vocabulary KLD of EXL3, GGUF and Transformers-loadable formats (AWQ, GPTQ, AutoRound, NVFP4, FP8, MLX packs dequantised) against cached BF16 logits; noise floor | Local only; needs the reference model; no published reference files or multi-model tables | [V] |
| [NVIDIA Model Optimizer `kld_eval_vllm.py`](https://github.com/NVIDIA/Model-Optimizer/tree/main/examples/llm_eval) | 5,825 | Apache-2.0 | Script added 15 Dec 2026 | Top-2048 KL between a base checkpoint and its ModelOpt quant, both in vLLM in-process | vLLM in-process only; ModelOpt exports; base model needed | [V] |
| [Quantdiff](https://github.com/MadhankumarAI/Quantdiff) | 0 | Apache-2.0 | 15 Dec 2026 | CLI comparing variants through Ollama, llama-server or OpenAI-compatible servers; top-k KLD with intervals | User serves the reference; no published reference or tables | [V] |
| [Intel AutoRound](https://github.com/intel/auto-round) | 1,727 | Apache-2.0 | 18 Dec 2026 | Accuracy tables (lm-eval tasks) for AutoRound, GPTQ, AWQ and others, including NVFP4 and GGUF | No distribution metric; algorithm-centric | [V] |
| [Intel Low-bit Quantized Open LLM Leaderboard](https://huggingface.co/spaces/Intel/low_bit_open_llm_leaderboard) | 233 likes | Apache-2.0 | Space paused; modified 20 Oct 2026 | Task-accuracy leaderboard for INT4 formats | Accuracy only; paused | [V] |
| [llm-compressor](https://github.com/vllm-project/llm-compressor) | 4,036 | Apache-2.0 | 18 Dec 2026 | Quantisation library, evaluation through lm-eval | No KLD tooling found | [V] |
| [lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness) | 14,695 | MIT | 16 Dec 2026 | Task accuracy, including through OpenAI-compatible completions | Requests `logprobs: 1`; cannot compute KLD | [V] |
| [oobabooga benchmark](https://oobabooga.github.io/benchmark.html) | 38 (site repo) | None found | 14 Apr 2026 | 48-question score for 868 models and quants across GGUF, EXL2, EXL3, AWQ, GPTQ | Opaque questions; no distribution metric | [V] |
| [sammcj/mlx-kld](https://github.com/sammcj/mlx-kld) | 3 | None found | 27 Apr 2026 | MLX KLD with a cached reference | MLX only; local | [V] |
| [alleyxd/quantpicker](https://github.com/alleyxd/quantpicker) | 8 | MIT | 16 Dec 2026 | Runs llama.cpp KLD against Q8_0 and picks the fastest quant under a threshold | GGUF only; Q8_0 reference | [V] |
| [riscoss63/servseal](https://github.com/riscoss63/servseal) | 1 | MIT | 15 Sep 2026 | Detects serving changes from sketched distributions | Change detection, not quality-loss tables | [V] |
| [iopsystems/llm-perf](https://github.com/iopsystems/llm-perf) | 7 | Apache-2.0 | 18 Nov 2026 | Captures logprobs during load tests and computes KL between two captures | Side feature; no reference or tables | [V] |
| r/LocalLLaMA post comparing Qwen3.6 27B GGUF with NVFP4, AWQ, AutoRound and FP8 (about Aug 2026) | n/a | n/a | One post | Cross-format KLD for 16 quants via llama.cpp and vLLM | One model, one post; read only through a mirror | [W] https://prismix.dev/news/4d0aff670c11 |
| Community GGUF tables (bartowski blog, uploader model cards) | n/a | Various | Ongoing | Per-uploader KLD or PPL for one model | GGUF only; no common reference | [V] https://huggingface.co/blog/bartowski/llama4-scout-off |

## Does the gap still hold?

**The idea gap no longer holds.** quantgap, created on 10 November 2026, implements the same design: a small published reference made once from the full-precision model, scored by anyone without the reference weights, with a leaderboard fed by pull requests. [V] https://github.com/saqlain2204/quantgap

**The data gap still holds.** No one publishes:

- references for 100B-class models (quantgap stops at about 32B) [V];
- cross-format tables that put NVFP4, AWQ, AutoRound, FP8, GGUF, EXL3 and MLX for the same model side by side, measured one way [I from the survey];
- results measured through live production servers (vLLM, SGLang, TensorRT-LLM) rather than local loaders. quantgap's server mode is untested on a live GPU. [V]

**Closest competitors:** quantgap for the method; sparkDash for Spark users and vLLM fidelity; localbench and Unsloth for published GGUF tables; exllamav3 `qbench` for a cross-format local harness. [I]

**Risk:** convergence. If quantgap gains a maintained server path and someone with large hardware publishes packs, the project's remaining edge is its tables. [I]

What PLAN does about this is in "Changes after research" at the end of [PLAN.md](../../PLAN.md).
