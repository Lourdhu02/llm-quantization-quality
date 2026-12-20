# Fingerprint format

**Status: Draft, format version 0, revised after research on 18 December 2026.** This is a proposal for review, not a published format. `quantkld` 0.1.0.dev0 writes format version `0.1` and reads any `0.x`. Version 0 may change without notice; version 1 is the first stable version and needs an ADR. Encoding: [ADR 0008](adr/0008-fingerprint-file-format.md). Schema: [schemas/fingerprint-manifest-0.schema.json](../schemas/fingerprint-manifest-0.schema.json).

A fingerprint is the published record of a full-precision model's token probabilities on one prompt-set version. See [METHODOLOGY.md](METHODOLOGY.md) for how it is made.

## Safe file format

- A fingerprint is data only. Reading it must not run code.
- Pickle, `torch.save` files, `joblib` files and NumPy object arrays are rejected, not converted.
- Encoding: a directory with `manifest.json`, `prompts.parquet` and one or more `topk-NNNNN.parquet` files ([ADR 0008](adr/0008-fingerprint-file-format.md)).
- The manifest lists every file with its SHA-256 and byte size. The manifest's own SHA-256 is published next to it, in the index and in `manifest.json.sha256`, and the tool checks all of them before loading.
- Readers require PyArrow 14.0.1 or later (earlier versions could run code from a malicious Parquet file, CVE-2023-47248) and refuse unknown extension types. [V] https://api.osv.dev/v1/vulns/GHSA-5wvp-7f3h-6wmm
- Readers check the format version and declared sizes before reading records, and refuse files larger than a set limit (provisional: 200 MB per file).

## Size

At about 60,000 scored positions and 64 alternatives, int32 ids and float32 logprobs come to about 31 MB before compression. Logprobs are float32 because float16 storage adds noise of about 1e-4 to KLD. [V] https://github.com/saqlain2204/quantgap/blob/main/docs/DECISIONS.md Working in [technical-fingerprint-files.md](research/technical-fingerprint-files.md).

## Required header fields

| Field | Meaning |
|---|---|
| `format_version` | Fingerprint format version, `MAJOR.MINOR` |
| `id` | Fingerprint id, `<model-short-name>@<prompt-set>` |
| `model.id` | Model repository id, for example on Hugging Face |
| `model.revision` | Exact commit or revision of the weights used |
| `model.precision` | Data type the reference ran in, for example BF16 |
| `model.licence` | Licence identifier of the model, see [MODEL-LICENSING.md](MODEL-LICENSING.md) |
| `tokenizer.id` and `tokenizer.revision` | Tokenizer used, if different from the model repository |
| `tokenizer.sha256` | Checksum of the tokenizer files, to detect a mismatch |
| `tokenizer.probe_text` and `tokenizer.probe_ids` | A short text and the ids the reference tokenizer gives it without special tokens; the client checks the server's tokenizer against them |
| `chat_template.sha256` | Checksum of the chat template applied; null when the prompt set has no chat prompts |
| `prompt_set.name` and `prompt_set.version` | Which prompts were used |
| `prompt_set.sha256` | Checksum of the prompt-set file |
| `server.name` and `server.version` | Server that produced the probabilities |
| `server.settings` | Settings that affect numerics: context length, KV cache data type, batch size, parallel layout |
| `sampling` | Temperature, top-p, top-k, seed, maximum new tokens |
| `k_ref` | Number of alternatives stored per position, at least 64 |
| `logprob_base` | Always natural log; stated for readers |
| `logprob_mode` | Raw, before sampling processors |
| `scored_tokens` | Always `prompt` (teacher forced) in v0.1 |
| `batch_invariant` | Whether the reference was recorded one request at a time or in a batch-invariant mode |
| `noise_floor` | Mean KLD and interval of a second reference recording against this one, at the default k |
| `hardware` | Accelerator and count, for information |
| `created` | UTC date the fingerprint was recorded |
| `recorder_version` | Tool version that recorded it |
| `counts.prompts` and `counts.scored_positions` | Row counts of `prompts.parquet` and of all `topk` files together |
| `files` | Path, SHA-256 and byte size of `prompts.parquet` and each `topk-NNNNN.parquet` |

## Records

One record per prompt, in prompt-set order:

| Field | Meaning |
|---|---|
| `prompt_id` | Stable id from the prompt set |
| `group` | `code`, `chat`, `tool_call_json` or `long_document` |
| `token_ids` | All token ids of the prompt after the chat template, in `prompts.parquet` |
| `score_mask` | Which positions are scored, in `prompts.parquet` |
| `actual_id`, `actual_logprob` | For each scored position: the actual next token id and its float32 log probability, in `topk-NNNNN.parquet` |
| `top_ids`, `top_logprobs` | For each scored position: `k_ref` ids and float32 log probabilities, sorted by probability, in `topk-NNNNN.parquet` |

Parquet columns, compressed with zstd:

| File | Columns |
|---|---|
| `prompts.parquet` | `prompt_id` string, `group` string, `token_ids` list of int32, `score_mask` list of bool |
| `topk-NNNNN.parquet` | `prompt_id` string, `position` int32, `actual_id` int32, `actual_logprob` float32, `top_ids` fixed-size list of `k_ref` int32, `top_logprobs` fixed-size list of `k_ref` float32 |

`topk` rows follow prompt order, at most 50,000 rows per file. Position 0 is never scored, because nothing precedes it.

Token text is not stored; ids are the key. A reader can decode ids with the tokenizer named in the header.

No API keys, endpoint URLs, host names or user paths are stored anywhere in the file.

## Versioning and compatibility

- `format_version` is `MAJOR.MINOR`.
- A **minor** change adds optional fields. Readers ignore fields they do not know. Old readers still read new minor versions.
- A **major** change removes or renames a field, changes a field's meaning or units, or changes the encoding. It needs an ADR, a release note and a migration note.
- Each tool release states which format versions it reads. A reader for an older major version stays for at least one minor release of the tool after a new major version, with a deprecation warning.
- The format version is separate from the prompt-set version. Two fingerprints are comparable only if their prompt-set versions, tokenizer checksums and chat template checksums match.
- A published fingerprint is never edited. A correction is a new file with a new `created` date, and the old one is marked superseded in the index.

## Hosting and index

- Fingerprints are hosted as Hugging Face datasets or GitHub release assets, never in the Git history.
- [fingerprints/](../fingerprints/README.md) holds the index (`index.json`) and one card per fingerprint. Ids are `<model-short-name>@<prompt-set>`.

## Open questions

- Parquet compression codec and row-group size, to be set from real files.
- Whether to ship a converter to and from quantgap packs, which use a similar manifest-plus-Parquet layout. [V] https://github.com/saqlain2204/quantgap/blob/main/docs/packs.md
