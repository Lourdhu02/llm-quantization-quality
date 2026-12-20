# fingerprints

Fingerprint **files are not stored in this repository.** This folder holds only the index that lists published fingerprints and where to download them. No fingerprint is published yet, so [index.json](index.json) is empty.

Implements: [docs/FINGERPRINT-FORMAT.md](../docs/FINGERPRINT-FORMAT.md) and [ADR 0008](../docs/adr/0008-fingerprint-file-format.md).

## Content

| Path | Content |
|---|---|
| `index.json` | One entry per published fingerprint: `id`, `model_id`, `model_revision`, `precision`, `licence`, `prompt_set`, `k_ref`, `noise_floor`, `url` (the directory that holds `manifest.json` and the Parquet files, ending in `/`), `manifest_sha256` and `status` (`current` or `superseded`) |
| `cards/<fingerprint-id>.md` (planned) | The card published with each fingerprint: what it is, licence notices the model requires, how it was recorded |

## Rules

- Fingerprint ids are `<model-short-name>@<prompt-set>`, for example `qwen3-32b@core-1`, with `-r2`, `-r3` for re-recordings.
- Files are hosted as Hugging Face datasets or GitHub release assets. Expected size is about 15 to 50 MB each ([technical-fingerprint-files.md](../docs/research/technical-fingerprint-files.md)).
- A fingerprint is published only after the licence check in [docs/MODEL-LICENSING.md](../docs/MODEL-LICENSING.md).
- A published fingerprint is never changed. A correction is a new id; the old entry is marked superseded.
- Never commit Parquet files, logits, weights or quant files here.

`quantkld fingerprints list` reads this index and `quantkld fingerprints fetch <id>` downloads a fingerprint into the local cache, checking the manifest against `manifest_sha256` and every file against the manifest. The index format is JSON so that reading it needs no extra dependency.
