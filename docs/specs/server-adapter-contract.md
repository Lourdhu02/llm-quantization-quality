# Server adapter contract

**Status: Draft, v0.1, 18 December 2026; implemented in `src/quantkld/servers/`, tested only against simulated replies.** Supported servers: [ADR 0009](../adr/0009-supported-servers-v0-1.md). Evidence: [technical-server-logprobs.md](../research/technical-server-logprobs.md).

An adapter turns one server family's API into the form the comparison needs. It never loads model files.

## What every adapter declares

| Capability | Values |
|---|---|
| `name` | `vllm`, `sglang`, `trtllm`, `llamacpp` |
| `modes` | `prompt` (one request per prompt) or `per_position` (one request per scored position) |
| `max_k` | Largest number of alternatives per position the server returns |
| `named_ids` | Whether the server can return logprobs for ids the client names |
| `token_id_prompts` | Whether the server accepts a prompt as token ids |
| `tokenize_endpoint` | How to check the tokenizer, if the server has one |
| `version_source` | Where the server version is read from |

`quantkld probe` reports these by asking the server, not by trusting the declaration.

## What every adapter must do

1. Send the fingerprint's token ids, not text, and apply no chat template.
2. Request raw logprobs, before sampling processors, at temperature 0 or the server's equivalent.
3. Return, for each scored position: the actual next token's logprob, and either the logprobs of the named reference ids or the server's top ids with logprobs.
4. Return token ids, never decoded strings, as the key for every alternative.
5. Use natural logarithms; convert if a server returns probabilities.
6. Record server name, version and the settings that change numerics.
7. Map failures to the exit codes in [cli-spec.md](cli-spec.md#exit-codes).
8. Never log or store API keys, URLs with credentials or host names.
9. Have one recorded fixture per supported server version ([TESTING.md](../TESTING.md)).

## Planned adapters

To be confirmed by the week-38 test. Parameter names are from source code read on 18 December 2026.

| Adapter | Mode | Request | Limits |
|---|---|---|---|
| `vllm` | prompt | `/v1/completions`, prompt as token ids, `prompt_logprobs: k`, one generated token or `echo` with `max_tokens: 0` | `k` up to the server's `--max-logprobs` (default 20; the reference needs 64 or more) |
| `sglang` | prompt | Native `/generate`, `input_ids`, `return_logprob`, `logprob_start_len: 0`, `max_new_tokens: 0`, `token_ids_logprob_rows` with the reference ids | Up to vocabulary size; coverage 100% |
| `trtllm` | prompt | `/v1/completions`, `echo: true`, `logprobs: k`, PyTorch backend | `k` up to 100; not on disaggregated workers |
| `llamacpp` | per_position (experimental) | `/completion`, prompt as token ids up to the position, `n_predict: 1`, `n_probs: k`, `cache_prompt: true` | One request per position; kept only if it matches prompt mode within the noise floor |

## Not supported in v0.1

| Server | Reason |
|---|---|
| Ollama | Generated-token logprobs only, at most 20; `/v1/completions` drops them; no token-id prompts |
| mlx-lm server | Generated-token logprobs only, at most 10 |
| TabbyAPI (ExLlamaV3) | Generated-token logprobs only |
| LM Studio | `top_logprobs` only on `/v1/responses`; prompt logprobs not found |

A new adapter needs an issue with `probe` output from a real server, an ADR if it adds a mode, and fixtures.

## Implementation notes for 0.1.0.dev0

These follow the request and reply shapes read from each server's source; the week-38 test confirms or corrects them.

| Adapter | Notes |
|---|---|
| `vllm` | Reads `choices[0].prompt_logprobs`, a list with one object per prompt token keyed by token id. Entries with a `rank` above k (the actual token) do not count towards the returned k. Tokenises through `/tokenize`, with `messages`, `add_generation_prompt` and `continue_final_message` for chat prompts. |
| `sglang` | Sends `token_ids_logprob_rows` with one row per input position (empty where nothing is scored) and `top_logprobs_num: k`; reads `meta_info.input_token_logprobs`, `input_top_logprobs` and `input_token_ids_logprobs`. Tokenises text through `/tokenize`; chat tokenisation is not available. |
| `trtllm` | Sends `echo: true` and `return_tokens_as_token_ids: true`; refuses a reply whose keys are decoded strings, because the contract needs token ids. No tokenize endpoint. |
| `llamacpp` | Sends `temperature: -1`, so `n_probs` reports a plain softmax of the logits; reads `completion_probabilities[0].top_logprobs` (or `top_probs`, converted to logs). The actual token's logprob is known only when it is among the returned alternatives. |

Every adapter sends token ids, never text, applies no chat template, maps transport failures and HTTP errors to exit code 3, and keeps host names out of its error messages.
