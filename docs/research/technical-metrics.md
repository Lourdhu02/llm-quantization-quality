# Metrics for quant loss

Checked on 18 December 2026.

## llama.cpp `llama-perplexity --kl-divergence`

- Two steps. First, `--kl-divergence-base <file>` with the full-precision model saves its logits for a text to a binary file. Second, `--kl-divergence` with the quant reads that file and compares. [V] https://github.com/ggml-org/llama.cpp/tree/master/tools/perplexity
- Outputs: perplexity ratio and difference, mean and percentile KL divergence, mean and percentile change in the probability of the correct token (Δp), RMS Δp, Pearson correlation, and "Same top p", the share of positions where both models pick the same top token. [V] same page
- The saved logits are full-vocabulary. The README gives 11 GiB for LLaMA 2 and 37 GiB for LLaMA 3 on Wikitext-2. [V] same page
- Saved logits are scaled to 16-bit integers, so the README's "f16" row shows only the error from that conversion. [V] same page
- The README carries a table for Llama 3 8B covering about 45 GGUF types. [V] same page
- Recent work: PR #34900 streams log-softmax per batch (16 December 2026), and #28169 makes KL computation respect `--chunks`. [S] https://github.com/ggml-org/llama.cpp/pull/34900, https://github.com/ggml-org/llama.cpp/pull/28169

## Other implementations

| Tool | Metric as implemented | Source |
|---|---|---|
| quantgap | KLD over the reference's top 32 plus one "tail" bucket for the rest, which it calls a lower bound on full KLD; KLD p99 and p99.9; top-1 agreement; perplexity ratio; bootstrap 95% interval over whole sequences, 1,000 resamples | [V] https://github.com/saqlain2204/quantgap/blob/main/docs/method.md |
| quantgap, server mode | Ids a server did not return are moved into the tail bucket for both models; results marked approximate | [V] same page |
| exllamav3 `qbench.py` | Full-vocabulary KLD against cached BF16 logits: mean, median, p10 to p99; KLD bucketed by reference confidence; a self-noise floor from rerunning the reference with BF16 rounding noise | [V] https://github.com/turboderp-org/exllamav3/blob/master/eval/qbench.py |
| exllamav3 `model_diff.py` | Perplexity per model, KLD both directions, top-K agreement, per-token KLD quantiles | [V] https://github.com/turboderp-org/exllamav3/tree/master/eval |
| NVIDIA Model Optimizer `kld_eval_vllm.py` | Conditional top-k (2048) KL between a base checkpoint and its quant, on greedy continuations of 300 prompts, 512 positions each | [V] https://github.com/NVIDIA/Model-Optimizer/tree/main/examples/llm_eval |
| sparkDash quality bench v2, "Fidelity" | Paired ΔNLL with bootstrap interval, top-1 agreement, tail loss, and a truncated top-K divergence it says is not a KL estimate, on about 34k tokens via vLLM `prompt_logprobs` | [V] https://github.com/MiaAI-Lab/sparkDash |
| localbench | KLD over the union of both top-40 lists, plus top-1 agreement, on about 250k tokens in 6 categories | [V] https://localbench.substack.com/p/gguf-benchmark-methodology |
| Fireworks | KLD over top-16 logprobs and a token rejection rate, prefill and generation separately | [W] https://fireworks.ai/blog/fireworks-quantization |
| lm-evaluation-harness, API models | Requests `logprobs: 1` with `echo` for loglikelihood tasks; refuses chat endpoints for them | [V] https://github.com/EleutherAI/lm-evaluation-harness |

## Literature

- "Accuracy is Not All You Need" (arXiv 2407.09141, July 2024) argues that matching benchmark accuracy hides changed answers. It proposes KL divergence and "flips", the share of answers that change between correct and incorrect. [V] https://arxiv.org/abs/2407.09141
- "Give Me BF16 or Give Me Death" (arXiv 2411.02355) reports task-accuracy recovery for FP8, INT8 and INT4 on Llama 3.1 across a large number of evaluations; the abstract does not mention KL. [V] https://arxiv.org/abs/2411.02355
- "An Empirical Study of Qwen3 Quantization" (arXiv 2505.02214) evaluates 5 post-training methods from 1 to 8 bits on task benchmarks. [V] https://arxiv.org/abs/2505.02214
- "The KL Divergence Is Never Negative, Except in PyTorch" warns about numerical error when KL is near zero. [S] https://arxiv.org/pdf/2611.30835

## Truncation and top-k

- Folding everything outside the reference's top-k into one tail bucket gives a coarser distribution, and KL on a coarsening can only be smaller or equal to the full KL. So top-k-plus-tail KLD is a lower bound. quantgap tests this numerically on 1,000 random pairs. [V] https://github.com/saqlain2204/quantgap/blob/main/docs/method.md
- servseal's README says a top-k logprob fingerprint "reports about half" of one specific serving change (a top-p 0.95 setting). That is a statement about one serving-layer shift, not a general rule for quant loss. [V] https://github.com/riscoss63/servseal
- When the server returns its own top-k rather than probabilities for the reference's ids, some reference ids have no quant value. Moving them into the tail on both sides keeps the result a valid lower bound but coarser. [V] quantgap method page above
- SGLang's `token_ids_logprob_rows` avoids that problem by returning the quant's logprob for named ids at each prompt position. [V] https://github.com/sgl-project/sglang/blob/main/docs/docs/basic_usage/sampling_params.mdx

## Choice for v0.1

From the evidence:

1. **Primary metric: mean KLD(reference ‖ quant) over the reference's top-k plus a tail bucket**, in nats, with a bootstrap interval over prompts. It is a lower bound, reported as such, and comparable only with numbers from the same k and prompt-set version. [I]
2. **Secondary:** KLD p99, top-1 agreement, perplexity ratio on the actual next token, and the share of positions where a reference id was missing from the quant's reply ("coverage"). [I]
3. **Not v0.1:** task "flips". They need task answers, which this project does not run. [I]
4. Numbers are never compared with llama.cpp's full-vocabulary KLD, which is higher by construction. [I]

The decision is recorded in [ADR 0007](../adr/0007-top-k-kld-metric.md) and specified in the [comparison spec](../specs/comparison-spec.md).
