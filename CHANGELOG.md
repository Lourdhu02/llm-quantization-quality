# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
Fingerprint and results data releases are versioned separately; see [docs/RELEASES.md](docs/RELEASES.md).

## [Unreleased]

### Added

- `quantkld` package and command (0.1.0.dev0), built with uv, for Python 3.11 to 3.13. Runtime dependencies: `httpx` and `pyarrow` 14.0.1 or later.
- Commands `probe`, `fingerprints list`, `fingerprints fetch`, `compare`, `record`, `noise-floor`, `validate` and `report`, with the exit codes of the CLI spec.
- Fingerprint format version 0.1: `manifest.json` with SHA-256 and size for every file, a `manifest.json.sha256` sidecar, `prompts.parquet` and `topk-NNNNN.parquet`. The reader checks checksums, sizes, format version, Parquet schemas and record consistency, refuses extension types and never unpickles.
- Server adapters: vLLM, SGLang (named-id scoring) and TensorRT-LLM in prompt mode, llama.cpp in experimental per-position mode. Not yet validated against real servers.
- Scoring: top-k KLD with a tail bucket, KLD p99, top-1 agreement, perplexity ratio, coverage, bootstrap 95% intervals over prompts, valid-run checks and the noise-floor comparison.
- Resumable runs with a cache keyed by fingerprint, server, model and k.
- Result files with validation, file naming and checks against URLs and local paths; Markdown table and static HTML page from `results/`.
- JSON Schemas for result files and fingerprint manifests in `schemas/`.
- Empty fingerprint index `fingerprints/index.json` and a tiny synthetic prompt set `prompts/example-1/` for tests and examples.
- CI step that validates result files and the fingerprint index.
- Project plan, research notes and roadmap.
- Contribution, governance, security, support and release policies.
- Draft methodology, fingerprint format, results and model licensing documents.
- Issue forms, pull request template, labels and CI workflows that skip until `pyproject.toml` exists.
- Research notes in `docs/research/`, checked on 18 December 2026, and a shorter `RESEARCH.md`.
- Draft v0.1 specs in `docs/specs/` and ADRs 0007 to 0010 (metric, fingerprint files, supported servers, package name).
- Folder skeleton with a README in each planned folder: `src/quantkld/`, `prompts/`, `fingerprints/`, `results/`, `schemas/`, `site/`, `tests/`, `examples/` and `scripts/`.

### Changed

- The fingerprint index is JSON (`fingerprints/index.json`) instead of YAML, so reading it needs no extra dependency.
- Placeholder READMEs in `src/` and `tests/` removed now that those folders hold code.
- Plan, roadmap, README, architecture, methodology, fingerprint format, results and licensing documents updated with research findings. See "Changes after research" in `PLAN.md`.
