# Fingerprint files: safe formats and size

Checked on 18 December 2026.

## Size

| Design | Size | Source |
|---|---|---|
| llama.cpp full-vocabulary base logits, Wikitext-2 | 11 GiB (LLaMA 2), 37 GiB (LLaMA 3) | [V] https://github.com/ggml-org/llama.cpp/tree/master/tools/perplexity |
| quantgap pack, top 32 at about 80,000 positions, float32 | About 20 MB | [V] https://github.com/saqlain2204/quantgap/blob/main/docs/DECISIONS.md |
| exllamav3 `qbench` reference cache | 50 GB default cap in the example project | [V] https://github.com/turboderp-org/exllamav3/blob/master/eval/qbench.py |

Working for this project [I]: each stored alternative is one int32 token id plus one float32 logprob, 8 bytes.

| Scored positions | Stored alternatives (k) | Uncompressed |
|---|---|---|
| 60,000 | 32 | 15.4 MB |
| 60,000 | 64 | 30.7 MB |
| 60,000 | 100 | 48.0 MB |

Plus the actual next token and its logprob at each position, under 1 MB. Compression gains on float32 logprobs are likely small; token ids compress better. [I] At these sizes a fingerprint fits a GitHub release asset or a Hugging Face dataset, not the Git history. [I]

## Format options

| Format | Code on load | Fits the data | Notes |
|---|---|---|---|
| Parquet with a JSON manifest | No, with a current PyArrow | Columnar tables with fixed-length list columns | quantgap uses `manifest.json` plus Parquet files [V] https://github.com/saqlain2204/quantgap/blob/main/docs/packs.md |
| safetensors | No; designed as a safe alternative to pickle [V] https://github.com/huggingface/safetensors | Dense arrays only; header metadata is string to string | Ragged per-prompt lengths need an offsets array [I] |
| JSON Lines, gzip | No | Any shape | Text floats roughly triple the size and slow loading [I] |
| NumPy `.npz` | Only if `allow_pickle` is off | Arrays | servseal ships `.seal.npz` files [V] https://github.com/riscoss63/servseal/tree/HEAD/reference-seals |

Security note: PyArrow 0.14.0 to 14.0.0 could run arbitrary code when reading a malicious Parquet or Arrow IPC file (CVE-2023-47248), fixed in 14.0.1. [V] https://api.osv.dev/v1/vulns/GHSA-5wvp-7f3h-6wmm A Parquet reader must pin PyArrow at or above the fixed version and refuse extension types it does not know. [I]

## Choice

Parquet files plus a small JSON manifest, with SHA-256 for every file in the manifest and a checksum of the manifest published beside it. It matches the data shape, is readable from many languages, and is the layout quantgap already uses, which keeps the door open to reading each other's files. [I] Decided as Proposed in [ADR 0008](../adr/0008-fingerprint-file-format.md); fields are in [FINGERPRINT-FORMAT.md](../FINGERPRINT-FORMAT.md).
