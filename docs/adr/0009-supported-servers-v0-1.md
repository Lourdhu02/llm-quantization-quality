# 0009. Supported servers for v0.1

- Status: Proposed, pending the week-38 test
- Date: 2026-12-18
- Deciders: Lourdhu02
- Supersedes: none

## Context

[ADR 0004](0004-probe-openai-compatible-endpoints.md) assumed any OpenAI-compatible endpoint with logprobs would do. Research ([technical-server-logprobs.md](../research/technical-server-logprobs.md)) found that teacher-forced comparison needs prompt-token logprobs, and only some servers return them:

| Server | Prompt-token logprobs |
|---|---|
| vLLM v0.35.0 | Yes, `prompt_logprobs`, 20 by default, uncapped with `--max-logprobs -1` [V] |
| SGLang v1.0.0 | Yes, native `/generate`; can score named ids per position [V] |
| TensorRT-LLM main | Yes, `echo` on the PyTorch backend, up to 100 [V] |
| llama.cpp server master | No; `echo` rejected [V] |
| Ollama, mlx-lm server, TabbyAPI, LM Studio | Generated tokens only [V] |

## Decision

v0.1 has two modes:

- **Prompt mode** (supported): vLLM, SGLang and TensorRT-LLM. One request per prompt, token ids in, prompt logprobs out.
- **Per-position mode** (experimental): llama.cpp server. One request per scored position with the prefix as token ids, one generated token and `n_probs`. Kept only if the week-38 test shows it matches prompt mode on the same GGUF within the noise floor.

Ollama, mlx-lm server, TabbyAPI and LM Studio are not supported in v0.1. MLX and EXL3 results are therefore not in the v0.1 tables.

The reference is recorded on vLLM or SGLang with at least 64 alternatives.

## Consequences

- v0.1 covers FP8, NVFP4, AWQ, GPTQ and AutoRound, and GGUF if per-position mode passes.
- The README and PLAN no longer say "any OpenAI-compatible endpoint".
- MLX and EXL3, both in PLAN's format list, wait for server support or for an optional local backend in a later version.
- Per-position mode costs one request per position, so a GGUF run is slower than a vLLM run.

## Alternatives considered

- Local backends (llama-cpp-python, mlx-lm, exllamav3) as quantgap and exllamav3 `qbench` do: covers all formats now, but contradicts ADR 0004's rule that the tool never loads model files, and duplicates quantgap.
- Generated-token comparison: works on every server, but the two models diverge after the first different token, which makes positions incomparable.
- Waiting for llama.cpp echo logprobs: PRs #15189 and #27537 are open with no merge date.
