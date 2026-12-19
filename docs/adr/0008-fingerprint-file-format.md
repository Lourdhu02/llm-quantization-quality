# 0008. Fingerprint files: Parquet plus a JSON manifest

- Status: Accepted (2026-12-19)
- Date: 2026-12-18
- Deciders: Lourdhu02
- Supersedes: none

## Context

[FINGERPRINT-FORMAT.md](../FINGERPRINT-FORMAT.md) left the encoding open between JSON Lines, Parquet and safetensors. Research ([technical-fingerprint-files.md](../research/technical-fingerprint-files.md)) found:

- At 60,000 positions and 64 stored alternatives, int32 ids and float32 logprobs come to about 31 MB uncompressed. [I]
- Float16 storage adds noise of about 1e-4 to KLD. [V] quantgap DECISIONS.md
- quantgap uses `manifest.json` plus Parquet files. [V]
- PyArrow before 14.0.1 could run code when reading a malicious Parquet file (CVE-2023-47248). [V]

## Decision

- A fingerprint is a directory: `manifest.json`, `prompts.parquet` (token ids and score masks) and one or more `topk-NNNNN.parquet` files (ids and float32 logprobs per scored position).
- The manifest lists every file with its SHA-256 and byte size. The manifest's own SHA-256 is published beside it.
- Readers require PyArrow 14.0.1 or later, refuse unknown extension types and check sizes before reading.
- Fingerprints are published as Hugging Face datasets or GitHub release assets, never in the Git history.

## Consequences

- Fingerprints are tens of megabytes, small enough to download per comparison.
- Field names can be chosen so a converter to and from quantgap packs is simple; full compatibility is not promised.
- Readers depend on PyArrow.

## Alternatives considered

- safetensors: safe and simple, but ragged per-prompt data needs offset arrays and metadata is string-only.
- JSON Lines with gzip: about three times larger and slow to parse.
- NumPy `.npz`: safe only with pickle disabled; easy to get wrong.
