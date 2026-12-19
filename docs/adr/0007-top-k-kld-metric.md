# 0007. Primary metric: top-k KL divergence with a tail bucket

- Status: Accepted (2026-12-19)
- Date: 2026-12-18
- Deciders: Lourdhu02
- Supersedes: none

## Context

[METHODOLOGY.md](../METHODOLOGY.md) left the divergence metric open. Research on 18 December 2026 ([technical-metrics.md](../research/technical-metrics.md)) found:

- llama.cpp, exllamav3 `qbench`, quantgap, localbench and NVIDIA's `kld_eval_vllm.py` all use KL divergence from the reference, with top-token agreement beside it. [V]
- Servers return a limited number of alternatives: 20 by default on vLLM, 100 on TensorRT-LLM, more on SGLang. [V]
- Folding everything outside the reference's top-k into one tail bucket gives a lower bound on full KL. [V] quantgap method page

## Decision

- Primary metric: mean KL(reference ‖ quant) in nats, over the reference's top-k ids plus one tail bucket, averaged over scored positions, with a bootstrap 95% interval over prompts.
- Secondary metrics: KLD p99, top-1 agreement, perplexity ratio on the actual next token, and coverage (share of reference ids the quant's server reported).
- Every result names its k. Results are compared only at the same k and prompt-set version.
- The tables call the number a lower bound and never compare it with llama.cpp's full-vocabulary KLD.

## Consequences

- One metric works on every server that returns at least 20 prompt alternatives.
- Where the server can return the quant's logprob for named ids (SGLang), coverage is 100% and the bound is tighter.
- Absolute values differ from other tools; only rankings within the project are comparable.

## Alternatives considered

- Full-vocabulary KLD: exact, but needs `--max-logprobs -1` or local logits and multi-gigabyte references.
- Perplexity ratio alone: hides changes that cancel out.
- Task flips ("Accuracy is Not All You Need"): needs task answers, out of scope for v0.1.
- Truncated divergence without a tail bucket: not a bound on anything.
