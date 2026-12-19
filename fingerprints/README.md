# fingerprints

Fingerprint **files are not stored in this repository.** This folder will hold only the index that lists published fingerprints and where to download them.

Implements: [docs/FINGERPRINT-FORMAT.md](../docs/FINGERPRINT-FORMAT.md) and [ADR 0008](../docs/adr/0008-fingerprint-file-format.md).

## Planned content

| Path | Content |
|---|---|
| `index.yaml` | One entry per published fingerprint: id, model id and revision, precision, licence, prompt-set version, k, noise floor, download URL, manifest SHA-256, status (current or superseded) |
| `cards/<fingerprint-id>.md` | The card published with each fingerprint: what it is, licence notices the model requires, how it was recorded |

## Rules

- Fingerprint ids are `<model-short-name>@<prompt-set>`, for example `qwen3-32b@core-1`, with `-r2`, `-r3` for re-recordings.
- Files are hosted as Hugging Face datasets or GitHub release assets. Expected size is about 15 to 50 MB each ([technical-fingerprint-files.md](../docs/research/technical-fingerprint-files.md)).
- A fingerprint is published only after the licence check in [docs/MODEL-LICENSING.md](../docs/MODEL-LICENSING.md).
- A published fingerprint is never changed. A correction is a new id; the old entry is marked superseded.
- Never commit Parquet files, logits, weights or quant files here.
