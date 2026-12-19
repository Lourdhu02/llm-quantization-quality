# Methodology

**Status: Draft, revised after research on 18 December 2026.** The method from [PLAN.md](../PLAN.md), with choices settled by [docs/research/](research/README.md). The week-38 test can still change it. Exact rules are in [docs/specs/](specs/README.md).

## The method

1. Serve the full-precision model on the maintainer's Spark machines with vLLM or SGLang, both of which return prompt-token logprobs. [V] [technical-server-logprobs.md](research/technical-server-logprobs.md)
2. Apply the chat template once and record, at every scored position of a fixed prompt set, the top 64 or more alternatives and the actual next token, with float32 logprobs. That record is the reference fingerprint.
3. Record a second time to measure the noise floor, and publish the fingerprint (tens of megabytes, no weights).
4. Anyone serves a quant of the same model on a supported server and runs `quantkld compare`. It sends the fingerprint's token ids (teacher forcing: the quant reads the same text, nothing is generated) and compares the returned distributions.
5. The difference is reported per prompt group and overall.

Step 4 does not need the full-precision weights. One Spark holds a BF16 27-35B model; for 100B-class models two Sparks hold FP8, and BF16 only if it fits with its KV cache. [I] The fingerprint states the precision it was recorded at.

quantgap uses the same teacher-forced, published-reference design for models up to about 32B. [V] https://github.com/saqlain2204/quantgap See [competitors.md](research/competitors.md).

## Prompt set

Four groups: code, chat, tool-call JSON and long documents. `core-1` has 188 prompts and about 60,000 scored positions. Any change makes a new version, and results from different versions are not compared. Prompts must be public and permissively licensed. Details: [prompt-set spec](specs/prompt-set-spec.md).

## What is recorded

For each scored position:

- The actual next token id and its log probability.
- The top `k_ref` alternative ids (at least 64) and their log probabilities, natural log, float32.

Special tokens and role markers are not scored; in chat prompts only assistant turns are scored.

## Metric

Mean KL(reference ‖ quant) over the reference's top-k ids plus one tail bucket, in nats, with a bootstrap 95% interval over prompts. This is a lower bound on full-vocabulary KLD. Also KLD p99, top-1 agreement, perplexity ratio and coverage. k defaults to 20, the smallest common server limit. [ADR 0007](adr/0007-top-k-kld-metric.md), [comparison spec](specs/comparison-spec.md).

## Controls

Fixed for the reference and recorded for every comparison:

- Model id and exact revision; for the quant, the repository revision or file SHA-256.
- Tokenizer and chat template SHA-256. The client also checks the server's tokenizer on a probe text and refuses on mismatch.
- Raw logprobs before sampling processors; k requested and returned.
- Server name and version, and settings that change numerics: context length, KV cache data type, batch size or batch-invariant mode, parallel layout.
- Hardware, for information.

## Noise floor

Inference is not batch-invariant by default, so repeat runs differ slightly. [V] https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/ The reference is recorded one request at a time or with vLLM's batch-invariant mode. [V] https://github.com/vllm-project/vllm/blob/main/docs/features/batch_invariance.md Every fingerprint carries a noise floor from a second recording, and quants inside it are shown as indistinguishable from the reference. [technical-determinism.md](research/technical-determinism.md)

## What this does not measure

A small difference in token probabilities does not prove equal quality on real tasks. Results are labelled as a distance from the full-precision model, not a task score. Validating the distance against task results is outside v0.1.

## Questions closed by research

| Question | Answer | Evidence |
|---|---|---|
| Divergence metric | Top-k KLD with a tail bucket | [technical-metrics.md](research/technical-metrics.md) |
| Top-k truncation | Tail bucket on both sides gives a lower bound; SGLang can score named ids | [technical-metrics.md](research/technical-metrics.md) |
| Prompt or generated tokens | Prompt tokens, teacher forced | [technical-server-logprobs.md](research/technical-server-logprobs.md) |
| Prompt-set size | 188 prompts, about 60,000 positions, provisional | [prompt-set spec](specs/prompt-set-spec.md) |
| Aggregation | Token-weighted means, bootstrap over prompts | [comparison spec](specs/comparison-spec.md) |

## Open questions

- **Comparability across servers.** Whether the same quant gives the same numbers on vLLM, SGLang and TensorRT-LLM. Week-38 test.
- **Noise floor size.** Measured per fingerprint; the valid-run thresholds are provisional until then.
- **Long documents.** Whether 8,000-token documents behave the same on every server's prefix cache and chunked prefill.
- **llama.cpp per-position mode.** Whether it matches prompt mode for the same GGUF.
