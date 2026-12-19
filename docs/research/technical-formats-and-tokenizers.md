# Formats, tokenizers and chat templates

Checked on 18 December 2026.

## The problem

A token-level comparison is meaningless if the quant reads different token ids from the reference. Three things can change the ids: a different tokenizer, a different chat template, or the server re-tokenising text differently. [I]

## Evidence

- quantgap stops with an error when the quant's token ids differ from the pack's, and "never fixes a mismatch silently". [V] https://github.com/saqlain2204/quantgap
- quantgap's pack manifest stores a tokenizer fingerprint and a probe-set hash. [V] https://github.com/saqlain2204/quantgap/blob/main/docs/packs.md
- quantgap masks special tokens and, in chat rows, scores only the assistant's reply. [V] https://github.com/saqlain2204/quantgap/blob/main/docs/method.md
- vLLM's logprob entries hold decoded text unless `return_tokens_as_token_ids` is set. [V] https://github.com/vllm-project/vllm/blob/v0.35.0/vllm/entrypoints/openai/completion/protocol.py
- SGLang's `token_ids_logprob_rows` needs an `input_ids` request, so it works on token ids by design. [V] https://github.com/sgl-project/sglang/blob/main/docs/docs/basic_usage/sampling_params.mdx
- sparkDash's Divergence category compares greedy replies for identical text, first divergence and loops, separately from token-level fidelity. [V] https://github.com/MiaAI-Lab/sparkDash
- The model-serving-minefield repository lists chat template and quant kernel traps across servers (182 stars, MIT). Only its description was read. [V] https://github.com/Blackwellboy/model-serving-minefield
- GGUF files carry their own tokenizer and chat template in metadata, so a GGUF can differ from the original repository if it was converted from an older revision. [I]

## Design rules that follow

1. The fingerprint stores token ids for every prompt, produced once by the reference tokenizer with the chat template already applied. [I]
2. The client sends those token ids to the quant's server, not text, on every server that accepts token-id prompts. No chat template is applied on the quant side. This removes template mismatches by construction. [I]
3. Before scoring, the client checks that the server's tokenizer maps a short probe text to the same ids as the fingerprint, and refuses on mismatch. Where a server exposes `/tokenize`, that endpoint is used. [I]
4. Special tokens and role markers are not scored. In chat prompts only assistant turns are scored. [I]
5. The fingerprint records the SHA-256 of the tokenizer files and of the chat template, as [FINGERPRINT-FORMAT.md](../FINGERPRINT-FORMAT.md) already requires. [I]

## Formats and their servers

| Format | Server path with prompt logprobs on 18 December 2026 | Source |
|---|---|---|
| FP8, NVFP4, AWQ, GPTQ, AutoRound | vLLM, SGLang, TensorRT-LLM (PyTorch backend) | [V] [technical-server-logprobs.md](technical-server-logprobs.md) |
| GGUF | None directly. llama.cpp server per-position fallback, untested | [V] same file |
| MLX | None. mlx-lm server returns 10 alternatives for generated tokens only | [V] same file |
| EXL3 | None. TabbyAPI returns generated-token logprobs only | [V] same file |

Whether vLLM's GGUF loader gives probabilities equal to llama.cpp's for the same file was not checked. [I]
