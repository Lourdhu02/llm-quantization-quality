# Functional spec

**Status: Draft, v0.1, 18 December 2026.**

## Purpose

Tell a quant user how far a quant's next-token probabilities are from the full-precision model, measured the same way for every format and server, against a published reference they do not have to run.

## Users

| User | Has | Wants |
|---|---|---|
| Quant user | One quant on a supported server | A number for that quant, and where it sits in the published table |
| Quant publisher | Several quants of one model | To compare their files with other publishers' on the same scale |
| Maintainer | Two DGX Spark machines | To record references, including 100B-class models, and run the tables |
| Submitter | A result file | To add it to the tables by pull request |
| Sibling project | Local Coding Agent Diagnostics | A stable result file to join with its own table ([ADR 0005](../adr/0005-results-feed-coding-agent-diagnostics.md)) |

## User stories

1. As a quant user, I list published fingerprints for my model, so I know whether I can measure it.
2. As a quant user, I check my server before a run, so I learn early whether it returns prompt logprobs and enough alternatives.
3. As a quant user, I compare my quant with a fingerprint in one command and get a result file and a short summary.
4. As a quant user, I am stopped with a clear message if my server's tokenizer does not match the fingerprint.
5. As a quant publisher, I compare several quants in one session and get one table.
6. As the maintainer, I record a reference fingerprint from a full-precision model on my own server, with its noise floor.
7. As a submitter, I validate my result file locally with the same check CI runs.
8. As a reader, I see each row's status, k, prompt-set version and whether it is inside the noise floor.
9. As the sibling project, I read result files without parsing the README.

## Scope for v0.1

- The `quantkld` command line tool ([cli-spec.md](cli-spec.md)).
- Prompt mode on vLLM, SGLang and TensorRT-LLM; per-position mode on llama.cpp's server if the week-38 test passes ([ADR 0009](../adr/0009-supported-servers-v0-1.md)).
- One prompt set, `core-1` ([prompt-set-spec.md](prompt-set-spec.md)).
- Reference fingerprints for about six models, at least one of them 100B-class.
- Results for the formats the supported servers run: FP8, NVFP4, AWQ, GPTQ, AutoRound, and GGUF if per-position mode passes.
- Result submission by pull request, validated in CI; a static results page.

## Non-goals for v0.1

- Speed, throughput or memory benchmarks.
- Task benchmarks or task "flips".
- Making quants, or hosting weights or quant files.
- Loading model files in the tool (no local backends).
- MLX and EXL3 results, until a server path returns prompt logprobs.
- Ollama, mlx-lm server, TabbyAPI and LM Studio.
- KV-cache quantisation as a variable of its own. It is recorded, not studied.
- Vision, audio or multimodal inputs.
- A graphical interface.

## Success criteria for v0.1

- A quant user goes from install to a valid result in under 15 minutes for a 30B-class quant on vLLM, excluding model download. *Provisional.*
- The reference scored against its own fingerprint on a second run gives a mean KLD below the published noise floor.
- The same quant measured on two supported servers agrees within the noise floor, or the difference is published as a finding.
