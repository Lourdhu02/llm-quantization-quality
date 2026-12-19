# CLI spec

**Status: Draft, v0.1, 18 December 2026.** Nothing here is built. Command name from [ADR 0010](../adr/0010-package-name-quantkld.md).

## Commands

| Command | Who | What it does | Writes |
|---|---|---|---|
| `quantkld probe` | Anyone | Asks a server what it supports: prompt logprobs, maximum alternatives, token-id prompts, named-id scoring, tokenizer endpoint, version | A capability report to stdout, or JSON with `--json` |
| `quantkld fingerprints list` | Anyone | Lists published fingerprints from the index, filtered by `--model` | Table to stdout |
| `quantkld fingerprints fetch <id>` | Anyone | Downloads a fingerprint into the local cache and checks every SHA-256 | Cache directory |
| `quantkld compare` | Anyone | Scores a quant on a server against a fingerprint | A result file and a summary |
| `quantkld record` | Maintainer | Records a reference fingerprint from a full-precision model on a server | A fingerprint directory |
| `quantkld noise-floor` | Maintainer | Scores the reference server against its own fingerprint and writes the noise floor into a new manifest | A fingerprint directory |
| `quantkld validate <path>` | Submitters and CI | Checks a result file or fingerprint against its schema and checksums, without network | Report to stdout |
| `quantkld report <results-dir>` | Maintainer and CI | Builds the results tables and the static page from result files | Markdown and HTML |

Planned example, not built: `quantkld compare --fingerprint qwen3-32b@core-1 --server vllm --base-url http://localhost:8000/v1 --model my-quant`

## Common options

| Option | Meaning |
|---|---|
| `--server {vllm,sglang,trtllm,llamacpp}` | Which adapter to use; `probe` can suggest one |
| `--base-url URL` | Server address. Never written to results |
| `--model NAME` | Model name the server expects |
| `--api-key-env NAME` | Name of the environment variable holding the key. Keys are never accepted as option values |
| `--k N` | Alternatives compared per position, default 20 |
| `--concurrency N` | Parallel requests, default 1 |
| `--timeout SECONDS` | Per request, default 120 |
| `--out PATH` | Output file or directory |
| `--json` | Machine-readable output on stdout |
| `--groups LIST` | Limit to some prompt groups; the result is marked `partial` |
| `--quant-source TEXT`, `--quant-format NAME` | Metadata required for submission |
| `--yes` | Skip the confirmation before a long run |

`compare` also needs `--fingerprint ID|PATH`. `record` also needs `--prompt-set NAME` and `--model-revision SHA`.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Success; for `compare`, a valid run |
| 1 | Unexpected error |
| 2 | Usage error: bad or missing option |
| 3 | Server cannot support the run: no prompt logprobs, too few alternatives, unreachable |
| 4 | Mismatch: tokenizer, prompt set or model does not match the fingerprint |
| 5 | Run finished but is not valid (coverage, floors, completeness or metadata); result written and marked invalid |
| 6 | Integrity failure: checksum, format version or size limit |

Rules for codes 3 to 6 are in [comparison-spec.md](comparison-spec.md#valid-run).

## Outputs

- **Result file**: one JSON file per run with the fields in [RESULTS.md](../RESULTS.md), the metrics in [comparison-spec.md](comparison-spec.md), per-group numbers, k, coverage, noise floor of the fingerprint, tool version and a SHA-256 of the fingerprint manifest. Named `<model>__<quant-format>__<quant-id>__<server>__<date>.json`.
- **Summary**: a short table on stdout. Progress goes to stderr so stdout stays parseable.
- **Fingerprint**: the directory layout in [FINGERPRINT-FORMAT.md](../FINGERPRINT-FORMAT.md).

## Behaviour rules

- No telemetry. The tool talks only to the server given and to the fingerprint index.
- Endpoint URLs, host names, API keys and local paths never appear in result files or fingerprints.
- Long runs print an estimate (requests and positions) and ask to continue unless `--yes`.
- Interrupted runs can resume from a cache keyed by fingerprint, server and model.
