# Comparison spec

**Status: Draft, v0.1, 18 December 2026; implemented in `src/quantkld/compare/`.** Metric choice: [ADR 0007](../adr/0007-top-k-kld-metric.md). Evidence: [technical-metrics.md](../research/technical-metrics.md), [technical-determinism.md](../research/technical-determinism.md).

## Inputs

- A fingerprint: for each scored position, the reference's top `k_ref` token ids with float32 logprobs, and the actual next token with its logprob. `k_ref` is at least 64.
- A quant reply for the same positions from a server adapter: either the quant's logprob for each of the reference's ids (SGLang), or the quant's own top `k_srv` ids and logprobs plus the actual next token (vLLM, TensorRT-LLM, llama.cpp per-position).

## Per-position computation

1. Take the reference ids at this position, up to `k`, where `k` is the run's declared k (default 20, the smallest common server limit).
2. Reference probabilities: `p_i` = exp of each stored logprob. Reference tail: one minus their sum.
3. Quant probabilities for the same ids, from the reply. If an id is missing from the quant's reply, move that id into the tail on **both** sides. Count it as missing.
4. Quant tail: one minus the sum of the quant probabilities kept.
5. KLD at this position: sum over kept ids of `p_i` times log(`p_i` / `q_i`), plus the same term for the two tails. Skip the tail term if the reference tail is below 1e-9.
6. Floor any quant probability at 1e-12 before taking its log, and count floors.
7. Top-1 agreement: whether the quant's highest-probability id equals the reference's.
8. Log probability of the actual next token, on both sides, for the perplexity ratio.

If the quant's reply does not include the actual next token (possible in per-position mode), the position is left out of the perplexity ratio on both sides and counted as `actual_missing`. A quant logprob for the actual token below log(1e-12) is floored and counted like any other floor.

All arithmetic in float64. Moving missing ids into both tails keeps the value a valid lower bound on full KLD. [V] https://github.com/saqlain2204/quantgap/blob/main/docs/method.md

## Aggregation

| Output | How |
|---|---|
| Mean KLD, overall and per group | Mean over all scored positions in scope (token-weighted) |
| KLD p99 | 99th percentile of per-position KLD |
| Top-1 agreement | Share of positions where the top ids match |
| Perplexity ratio | exp(mean negative log q of actual token) divided by exp(mean negative log p of actual token) |
| Coverage | Share of (position, reference id) pairs the quant reported |
| 95% interval | Bootstrap over prompts, 1,000 resamples, fixed seed 0; prompts resampled whole because positions in one prompt are not independent |

## Valid run

A result is valid only if all of these hold. Thresholds are *provisional*.

| Check | Rule | Exit code if it fails |
|---|---|---|
| Fingerprint integrity | Manifest and every file match their SHA-256; format version supported | 6 |
| Prompt set | Prompt-set version and SHA-256 match the fingerprint | 4 |
| Tokenizer | The server tokenises the fingerprint's probe text to the same ids; servers without a tokenize endpoint (TensorRT-LLM) are recorded as `unavailable` and not stopped | 4 |
| Completeness | Every prompt returned; no position missing | 5 |
| Effective k | The server returned at least 20 alternatives per position, or scored named ids | 3 |
| Coverage | At least 0.95 overall | 5 |
| Floors | At most 0.1% of positions floored | 5 |
| Metadata | All fields required by [RESULTS.md](../RESULTS.md) present | 5 |

Runs with fewer prompts (a quick look) are allowed but are marked `partial` and cannot be submitted.

## Noise floor

- Every fingerprint carries a noise floor: the reference scored against its own fingerprint on a second recording, at the same k. Where possible, also on a second supported server.
- A quant whose mean KLD interval overlaps the noise floor is shown as "indistinguishable from reference", not ranked.
- Two results for the same quant "agree" when their mean KLD intervals overlap. Until noise floors are measured, no result is marked Reproduced ([RESULTS.md](../RESULTS.md)).

## Recording rules for the reference

- One request at a time, or vLLM with `VLLM_BATCH_INVARIANT=1`; the choice is recorded.
- Raw logprobs, before any sampling processor (vLLM `logprobs_mode=raw_logprobs`, the default).
- BF16 weights where they fit; otherwise FP8, stated in `model.precision` and in the table header.

## What the numbers are not

A small KLD does not prove equal task quality. The tables say "distance from the reference", give k, and never compare with llama.cpp's full-vocabulary KLD.
