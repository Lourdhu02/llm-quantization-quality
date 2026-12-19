# Determinism and the noise floor

Checked on 18 December 2026.

## Evidence

- Thinking Machines (10 September 2025) argue that inference is not batch-invariant: kernel numerics change with batch size, and server load sets the batch size. In their test, 1,000 temperature-0 completions of Qwen3-235B gave 80 different outputs, first diverging at token 103. [V] https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/
- vLLM has a batch-invariant mode, `VLLM_BATCH_INVARIANT=1`, marked beta, on NVIDIA GPUs with compute capability 8.0 or higher, some AMD GPUs and Intel XPUs. [V] https://github.com/vllm-project/vllm/blob/main/docs/features/batch_invariance.md
- llama.cpp issue #30175 reports non-deterministic flash-attention prefill on one AMD setup. [V] https://github.com/ggml-org/llama.cpp/issues/30175 (title and state only)
- exllamav3's `qbench.py` measures a self-noise floor by rerunning the BF16 reference with rounding noise injected. [V] https://github.com/turboderp-org/exllamav3/blob/master/eval/qbench.py
- quantgap reports the same Q8_0 file at KLD 0.002720 on a laptop CPU and 0.002694 on a Colab GPU, about 1% apart, on a 0.5B model. [V] https://github.com/saqlain2204/quantgap
- sparkDash records engine details and noise floors and uses McNemar tests for paired comparisons. [V] https://github.com/MiaAI-Lab/sparkDash
- llama.cpp stores reference logits as scaled 16-bit integers, and its "f16" row shows only that conversion error. [V] https://github.com/ggml-org/llama.cpp/tree/master/tools/perplexity

## What this means

1. Prompt-token scoring is less exposed to non-determinism than generation, because no sampled token feeds back into the next step. Batch effects still change the numbers slightly. [I]
2. The reference must be recorded with one request at a time, or with vLLM's batch-invariant mode, and the setting stored in the fingerprint. [I]
3. Every fingerprint needs a measured noise floor: the reference scored against its own fingerprint on a second run, and on a second server where possible. A quant result inside the noise floor is reported as "indistinguishable", not ranked. [I]
4. Low-bit quants of small models reach mean KLD around 0.002 to 0.003 at Q8_0 in quantgap's table. A noise floor of the same order would make 8-bit results unrankable, which is acceptable if reported. [I] based on [V] quantgap table above
5. Fingerprint values must be stored at float32 or better; quantgap found float16 storage added noise of about 1e-4 to KLD. [V] https://github.com/saqlain2204/quantgap/blob/main/docs/DECISIONS.md

These rules are in the [comparison spec](../specs/comparison-spec.md) under "valid run".
