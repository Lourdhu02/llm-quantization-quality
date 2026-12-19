# Server logprobs

Checked on 18 December 2026. This is the central feasibility question: can a client get enough probability information from an inference server's HTTP API to compare a quant with a reference fingerprint?

## Why prompt-token logprobs matter

The comparison feeds the same fixed text to the reference and the quant and compares their next-token distributions at every position. This is teacher forcing: no text is generated, so the two models never drift onto different continuations. It needs the server to return logprobs for **prompt** positions, not only for tokens it generates. [I]

quantgap, exllamav3's `qbench.py`, llama.cpp's `llama-perplexity` and localbench all use this teacher-forced design. [V] https://github.com/saqlain2204/quantgap/blob/main/docs/method.md, https://github.com/turboderp-org/exllamav3/blob/master/eval/qbench.py, https://github.com/ggml-org/llama.cpp/tree/master/tools/perplexity, https://localbench.substack.com/p/gguf-benchmark-methodology

## Summary table

| Server (version or commit read) | Prompt-token logprobs | Max top-k per position | Request ids of chosen tokens | Formats it serves |
|---|---|---|---|---|
| vLLM v0.35.0 | Yes, `prompt_logprobs` on `/v1/completions` and `/v1/chat/completions` | 20 by default, set by `--max-logprobs`; `-1` removes the cap | Yes for generated positions (`logprob_token_ids`); no for prompt positions | FP8, NVFP4, AWQ, GPTQ, AutoRound and other compressed-tensors formats [I] |
| SGLang v1.0.0 | Yes, native `/generate` with `logprob_start_len`; `/v1/completions` with `echo` sets it too | Up to vocabulary size | Yes for prompt positions (`token_ids_logprob_rows`) | As vLLM [I] |
| TensorRT-LLM (main, 18 Dec 2026) | Yes, `echo` with `logprobs` on the PyTorch backend; not on disaggregated workers | 100 | Not found | NVFP4, FP8 and others [I] |
| llama.cpp server (master, 16 Dec 2026) | No. `/v1/completions` rejects `echo` | No cap found in the request schema | No | GGUF |
| Ollama v0.40.24 | No, generated tokens only | 20 | No | GGUF |
| mlx-lm server v0.32.2 | No, generated tokens only | 10 | No | MLX |
| TabbyAPI (ExLlamaV3), 13 Dec 2026 | No `echo` field found; generated tokens only | Not checked | No | EXL3 |
| LM Studio 0.3.39 | Not found; `top_logprobs` added on `/v1/responses` | Not checked | No | GGUF, MLX |

Evidence for each row follows.

## vLLM

- `CompletionRequest` has `echo`, `logprobs`, `prompt_logprobs` and `logprob_token_ids`. If `echo` is set and `prompt_logprobs` is not, the server uses `logprobs` for the prompt. [V] https://github.com/vllm-project/vllm/blob/v0.35.0/vllm/entrypoints/openai/completion/protocol.py
- `ChatCompletionRequest` also has `prompt_logprobs`, and the response carries `prompt_logprobs` keyed by token id. [V] https://github.com/vllm-project/vllm/blob/v0.35.0/vllm/entrypoints/openai/chat_completion/protocol.py
- `max_logprobs` defaults to 20, copied from the OpenAI Chat Completions default; `-1` means no cap and "may cause OOM". [V] https://github.com/vllm-project/vllm/blob/v0.35.0/vllm/config/model.py
- `logprobs_mode` defaults to `raw_logprobs`, values before any logit processor. For prompt logprobs, raw and processed modes give the same result. [V] same file
- `logprob_token_ids` returns logprobs for named vocabulary ids, but only "at each generated position". [V] completion protocol file above
- `return_tokens_as_token_ids` makes logprob entries carry token ids instead of decoded text. [V] completion protocol file above
- Latest release v0.35.0, published 8 December 2026. [V] https://github.com/vllm-project/vllm/releases

Consequence: with `--max-logprobs -1`, vLLM can return the full vocabulary at every prompt position, so exact KLD is possible but memory-heavy. With the default, the client gets the top 20 plus the actual token. [I]

## SGLang

- Native sampling parameters: `return_logprob`, `logprob_start_len` (default -1 means output tokens only), and `top_logprobs_num`. The docs say `top_logprobs_num` must be in `[0, vocab_size]` and is not capped at OpenAI's 20. [V] https://github.com/sgl-project/sglang/blob/main/docs/docs/basic_usage/sampling_params.mdx
- `token_ids_logprob_rows` takes one list of token ids per scored input token, with `max_new_tokens=0` and `input_ids`. This lets a client ask for the quant's logprob of exactly the reference's top-k ids at every prompt position. [V] same page
- On `/v1/completions`, `echo` with `logprobs` sets `logprob_start_len=0`, but the code logs a warning that says to use the native `/generate` API for prompt logprobs. [V] https://github.com/sgl-project/sglang/blob/main/python/sglang/srt/entrypoints/openai/serving_completions.py
- Latest release v1.0.0, 4 December 2026. [V] https://github.com/sgl-project/sglang/releases

Consequence: SGLang's native API is the best fit found. It can return the quant's probability for every reference top-k id, which removes the "different top-k sets" problem. [I]

## TensorRT-LLM

- `/v1/completions`: "an echoed prompt reports its logprobs too, on PyTorch". It does not on disaggregated workers or external engines. [V] https://github.com/NVIDIA/TensorRT-LLM/blob/main/tensorrt_llm/serve/openai_protocol/completions.py
- `logprobs` above 1 needs the PyTorch backend or `gather_generation_logits`. [V] same file
- `MAX_TOP_LOGPROBS = 100`. [V] https://github.com/NVIDIA/TensorRT-LLM/blob/main/tensorrt_llm/sampling_params.py
- Latest release v1.3.0, 20 November 2026. Whether that release has the echo path was not checked; the lines above are from `main`. [V] https://github.com/NVIDIA/TensorRT-LLM/releases

## llama.cpp server

- `n_probs` (alias `logprobs`) returns the top N tokens "for each generated token". [V] https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md
- `oaicompat_completion_params_parse` throws "Only no echo is supported" when `echo` is true. [V] https://github.com/ggml-org/llama.cpp/blob/master/tools/server/server-common.cpp (last commit to the file 16 December 2026)
- Chat completions: `top_logprobs` defaults to 20 when `logprobs` is true. [V] same file
- Issue #27174 reported that echo returned only generated-token logprobs and that this silently breaks loglikelihood evaluations. It was closed as stale on 1 October 2026. PRs #15189 and #27537, which add echo logprobs, are open and unmerged. [V] https://github.com/ggml-org/llama.cpp/issues/27174, https://github.com/ggml-org/llama.cpp/pull/27537, https://github.com/ggml-org/llama.cpp/pull/15189
- localbench needed a patched llama.cpp to get prompt logprobs. [V] https://localbench.substack.com/p/gguf-benchmark-methodology
- Latest release tag v1.2.0, 16 December 2026. [V] https://github.com/ggml-org/llama.cpp/releases

**Per-position fallback.** A client can still read the distribution at prompt position *i* by sending tokens `0..i-1` as the prompt with one generated token and `n_probs` set. The top-N of that one generated token is the distribution at position *i*. With prompt caching, each request adds one token to a cached prefix. This costs one request per scored position. [I] Not tested. Whether `n_probs` returns raw softmax values at temperature 0 needs the week-38 test; the README says that for temperature below 0 the probabilities are a plain softmax of the logits. [V] README above

## Ollama

- `top_logprobs` must be between 0 and 20. [V] https://github.com/ollama/ollama/blob/main/server/routes.go
- The OpenAPI file describes logprobs for "the generated tokens" only. [V] https://github.com/ollama/ollama/blob/main/docs/openapi.yaml
- PR #19692 says `/v1/completions` accepts `logprobs` but never returns them; it is open. [V] https://github.com/ollama/ollama/pull/19692
- quantgap does not support Ollama because it "does not return the model's scores for the input text". [V] https://github.com/saqlain2204/quantgap
- Ollama does not accept token-id prompts in its documented API, so the per-position fallback would re-tokenise text prefixes. [I]

## mlx-lm server

- `top_logprobs` is validated with `min_val=0, max_val=11`, and `SERVER.md` says "any value between 1 and 10". [V] https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/server.py, https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/SERVER.md
- Logprobs are for generated tokens. No `echo` handling was found. [V] same files
- Latest release v0.32.2, 16 October 2026. [V] https://github.com/ml-explore/mlx-lm/releases

## TabbyAPI (ExLlamaV3)

- Returns `logprobs` and `top_logprobs` for generated tokens, converted from ExLlamaV3 probabilities. No `echo` field was found in the completion types. [V] https://github.com/theroyallab/tabbyAPI/blob/main/endpoints/OAI/types/completion.py, https://github.com/theroyallab/tabbyAPI/blob/main/backends/exllamav3/model.py
- Whether its probabilities are taken before or after sampling filters was not checked. [I]
- Licence AGPL-3.0, 1,569 stars, last push 13 December 2026. [V] https://github.com/theroyallab/tabbyAPI

## LM Studio

- 0.3.39 added "Support for `top_logprobs`" on `/v1/responses`. [V] https://lmstudio.ai/changelog/lmstudio/lmstudio-v0.3.39
- No evidence of prompt-token logprobs was found. [S] https://www.lmstudio.ai/docs/developer/api-changelog

## What this means for the project

1. "Any OpenAI-compatible endpoint" does not hold. Only vLLM, SGLang and TensorRT-LLM return prompt-token logprobs through their APIs. [I]
2. Those three cover the formats vLLM-class servers run: FP8, NVFP4, AWQ, GPTQ and AutoRound. [I]
3. GGUF can be measured through llama.cpp's server only with the per-position fallback, until echo logprobs land. [I]
4. MLX and EXL3 have no server path with prompt logprobs. The per-position fallback with 10 alternatives on mlx-lm, or with TabbyAPI, is possible in principle but untested. [I]
5. Top-k is 20 on vLLM by default, 100 on TensorRT-LLM, and up to the vocabulary on SGLang and on vLLM with `--max-logprobs -1`. The fingerprint should store more alternatives than the quant side returns, so the comparison is limited by the quant's server, not the reference. [I]
6. Requests should send token ids, not text, wherever the server accepts them, so the quant reads exactly the reference's tokens. [I]

These points are carried into [ADR 0009](../adr/0009-supported-servers-v0-1.md) and the [server adapter contract](../specs/server-adapter-contract.md).
