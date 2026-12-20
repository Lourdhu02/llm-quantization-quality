# Testing

Run tests with `uv run pytest`; see [DEVELOPMENT.md](DEVELOPMENT.md).

## Current tests

| Folder | What it covers |
|---|---|
| `tests/unit/` | Checksums, JSON field checks, prompt-set loading, fingerprint writer and reader (tampered files, size limits, format versions, extension types, pickle in place of Parquet), metrics (hand-computed values, the tail rule, floors, the lower-bound property), aggregation and bootstrap, result validation, tables and the static page |
| `tests/integration/` | Each adapter, the probe, the run cache, the recorder and noise floor, the fingerprint index and fetch, and every CLI command end to end |
| `tests/synthetic.py` | Random reference distributions from fixed seeds and tiny fingerprints written to `tmp_path` |
| `tests/fake_servers.py` | Simulated vLLM, SGLang, TensorRT-LLM and llama.cpp servers behind `httpx.MockTransport`, shaped like each server's documented reply, driven by a deterministic synthetic model |

No test uses a real model, server, tokenizer or the network. The simulated replies follow the response shapes read from each server's source code; they are not recorded fixtures. Recorded fixtures from real servers, as required below, are added after the week-38 test.

## Kinds of test

| Kind | What it covers | Network or GPU |
|---|---|---|
| Unit | Parsing, format version checks, metadata validation, scoring arithmetic on small hand-written inputs | No |
| Fixture | Server adapters, using recorded responses from real servers | No |
| Golden file | Fingerprint and report output, compared byte for byte or field by field with a committed expected file | No |
| Live | A real server and model, run by hand before a release | Yes |

The default `pytest` run, and CI, include unit, fixture and golden-file tests only. Live tests are marked so they are skipped unless asked for, and are never required in CI.

## Fixtures from real servers

- Record one fixture per server and version the adapter supports, for example a vLLM response and a llama.cpp server response to the same short prompt.
- Name each fixture after the server and version that produced it, and note the request settings next to it.
- Remove API keys, endpoint hosts and anything private before committing. Use a public test prompt.
- When a server changes its response shape, add a new fixture; keep the old one while that version is supported.

## Golden files

- Golden files cover the fingerprint writer, the fingerprint reader and the report.
- Update golden files only on purpose, in their own commit, and explain the difference in the pull request. A golden file change that alters a published format needs an ADR.

## Numeric tolerances

Probabilities differ slightly across platforms, Python versions and libraries, and CI runs on Linux, Windows and macOS.

- Never compare computed floating-point scores with `==`. Use `pytest.approx` or `math.isclose` with an explicit tolerance.
- State both the absolute and the relative tolerance, and write the reason next to the test.
- Use exact comparison only for values that are copied, not computed, such as token strings, token ids and logprobs read from a fixture.
- Tolerances in tests are not the tolerance for deciding whether two published results agree. That rule belongs in [RESULTS.md](RESULTS.md).

## Determinism

- Unit and fixture tests use no network, no clock and no randomness unless a seed is fixed in the test.
- Test output must not depend on dictionary order, file system order or the current locale.

## When a regression test is required

- Every bug fix, written so it fails before the fix.
- Any change to how an adapter reads a server's logprobs.
- Any change to the fingerprint reader or writer, or to format version checks.
- Any change to scoring, with a golden-file update explained in the pull request.
- Any change to result validation, including a case that must be rejected.
- Any security fix, especially in file loading.
