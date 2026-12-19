# results

Result files submitted by pull request will live here. There are no results yet.

Implements: [docs/RESULTS.md](../docs/RESULTS.md) and [docs/specs/comparison-spec.md](../docs/specs/comparison-spec.md).

## Layout (planned)

One folder per fingerprint id, for example `results/qwen3-32b@core-1/`, holding one file per run named `<model>__<quant-format>__<quant-id>__<server>__<date>.json`.

## Rules

- One JSON file per run, written by `quantkld compare`, never edited by hand.
- One pull request per model.
- CI validates each file with `quantkld validate` and read-only permissions; nothing from a submission is executed.
- Results marked `partial` or invalid are not accepted.
- Retracted results stay in place with a `retracted` status and a reason.
- No endpoint URLs, host names, API keys or local paths.
- Result data is planned to be released under CC-BY-4.0; this needs maintainer confirmation before the first data release.
