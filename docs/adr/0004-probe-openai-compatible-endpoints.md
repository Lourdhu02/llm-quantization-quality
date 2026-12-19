# 0004. Probe OpenAI-compatible endpoints with logprobs

- Status: Proposed, pending the week-38 test
- Date: 2026-12-18
- Deciders: Lourdhu02

## Context

PLAN's first version calls for "a command-line tool that probes any OpenAI-compatible endpoint with logprobs". The week-38 test checks vLLM, llama.cpp's server and one more of SGLang, an MLX server or Ollama. Whether their logprob output is consistent enough could not be verified in research ([RESEARCH.md](../../RESEARCH.md)).

## Decision

The tool talks to servers through their OpenAI-compatible HTTP endpoint and requests logprobs. Differences between servers are handled by small server adapters ([ARCHITECTURE.md](../ARCHITECTURE.md)). The tool does not load model files itself.

## Consequences

- Users can measure any quant their server can run, in any format, on any hardware.
- The tool never deserialises model files, which removes a class of security risk.
- Each server may report probabilities differently (PLAN risks); adapters and fixtures per server version are needed ([TESTING.md](../TESTING.md)).
- Servers without logprobs on an OpenAI-compatible endpoint are out of scope.

## Alternatives considered

- Loading quants directly with each format's library: one integration per format, and the tool would have to handle untrusted model files.

## Research note, 18 December 2026

Research found that only vLLM, SGLang and TensorRT-LLM return prompt-token logprobs through their APIs; llama.cpp's server, Ollama, the mlx-lm server, TabbyAPI and LM Studio return logprobs for generated tokens only ([technical-server-logprobs.md](../research/technical-server-logprobs.md)). "Any OpenAI-compatible endpoint" is therefore too broad. The rule that the tool talks only to servers and never loads model files stands; which servers and modes v0.1 supports is proposed in [ADR 0009](0009-supported-servers-v0-1.md).
