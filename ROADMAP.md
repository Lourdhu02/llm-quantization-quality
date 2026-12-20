# Roadmap

Week numbers come from [PLAN.md](PLAN.md). Nothing here is a promise; the stop rule below can end the project after milestone 1.

## Milestone 0: repository setup

- [x] Plan and research notes.
- [x] Contribution, governance, security and release policies.
- [x] Draft methodology, fingerprint format and results policy.
- [x] Research checked on 18 December 2026 ([docs/research/](docs/research/README.md)), v0.1 specs drafted ([docs/specs/](docs/specs/README.md)) and folder skeleton created.
- [x] Option A chosen on 2026-12-19; B stays the fallback at the week-38 check ([PLAN.md](PLAN.md#options)).
- [ ] Repository public on GitHub, Discussions and private vulnerability reporting enabled.
- [ ] Labels applied from `.github/labels.yml`.

## Milestone 1: the week-38 test (2 hours)

Research found that only vLLM, SGLang and TensorRT-LLM return prompt-token logprobs ([technical-server-logprobs.md](docs/research/technical-server-logprobs.md)). The test now checks that they work as their source code says, and whether llama.cpp's server can be used one position at a time.

- [ ] vLLM: `prompt_logprobs` on a token-id prompt; count returned; keys are token ids.
- [ ] SGLang: native `/generate` with `token_ids_logprob_rows`; a value for every named id.
- [ ] llama.cpp server: per-position mode on three GGUF quants; ranking matches `llama-perplexity --kl-divergence`.
- [ ] Record one reference twice and measure the noise floor.
- [ ] Check whether quantgap has added live-server results for large models ([PLAN.md](PLAN.md#options)).
- [ ] Accept or reject [ADR 0002](docs/adr/0002-published-reference-fingerprint.md), [ADR 0004](docs/adr/0004-probe-openai-compatible-endpoints.md) and [ADR 0009](docs/adr/0009-supported-servers-v0-1.md); set the provisional thresholds in the [comparison spec](docs/specs/comparison-spec.md).

### Stop rule

If neither vLLM nor SGLang returns usable prompt-token probabilities, this project stops and one of the alternatives in [PLAN.md](PLAN.md) is built instead: an audio skill for coding agents, a desktop workbench for LLM training data, or a successor to TagGUI. The README will then say the project is stopped and why, and the repository will be archived as described in [GOVERNANCE.md](GOVERNANCE.md).

## Milestone 2: first version (weeks 39 to 48, about 70 hours)

- [x] The `quantkld` command with vLLM, SGLang and TensorRT-LLM adapters, and llama.cpp per-position mode if it passed the test ([CLI spec](docs/specs/cli-spec.md)). Code and tests with simulated replies exist; validation on real servers waits for the week-38 test.
- [x] Scoring against a reference fingerprint ([comparison spec](docs/specs/comparison-spec.md)).
- [ ] Prompt set `core-1`: code, chat, tool-call JSON and long documents ([prompt-set spec](docs/specs/prompt-set-spec.md)).
- [ ] Reference fingerprints for about six models, at least one 100B-class.
- [ ] About 60 measured quants across FP8, NVFP4, AWQ, GPTQ, AutoRound and GGUF.
- [ ] A static results page. The generator exists (`quantkld report`); the page waits for results.
- [ ] Submissions by pull request, validated in CI. CI already runs `quantkld validate` and `quantkld report` on `results/`; the first real submission is still to come.
- [ ] README with the results table at the top.

## Milestone 3: launch (week 49)

- [ ] `quantkld` name registered on PyPI ([ADR 0010](docs/adr/0010-package-name-quantkld.md)), then `v0.1.0` released as described in [docs/RELEASES.md](docs/RELEASES.md).
- [ ] First data release of fingerprints and results.
- [ ] Links between this project and Local Coding Agent Diagnostics.
- [ ] Launch posts as planned in [launch-and-community.md](docs/research/launch-and-community.md#launch-plan-implied).

## Known risks

From [PLAN.md](PLAN.md):

- Only three servers return prompt-token logprobs; GGUF depends on an untested per-position mode.
- quantgap or sparkDash may add live-server support for large models first.
- The metric is a lower bound on full KLD because servers return a limited number of alternatives.
- Run-to-run noise may hide differences between 8-bit quants.
- A small difference in token probabilities does not prove equal quality on real tasks.
- The tables must stay large and current to be worth visiting.

## Out of scope for v0.1

- Speed or throughput benchmarks. Other tools already publish speed.
- Making quants. The tool measures quants that already exist.
- Hosting or redistributing model weights or quant files.
- Task benchmarks such as GSM8K or MMLU.
- A graphical interface. The results page is static.
- Servers that do not return prompt-token logprobs: Ollama, the mlx-lm server, TabbyAPI and LM Studio. MLX and EXL3 results wait for a server path.
- Loading model files in the tool (local backends).
