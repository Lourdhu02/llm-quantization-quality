# Claims check

Every claim in RESEARCH.md (collected 16 December 2026) and PLAN.md, checked against its source on 18 December 2026. Star counts, licences and push dates come from the GitHub API on that date. [V] unless stated.

Results: **Confirmed**, **Corrected** (correct value given), **Could not verify**.

## Demand and comparators

| Claim | Result | Value on 18 December 2026 | Source |
|---|---|---|---|
| llmfit: 41.3k stars, MIT | Confirmed | 41,504 stars, MIT, pushed 18 Dec 2026 | [V] https://github.com/AlexsJones/llmfit |
| llmfit estimates speed only and uses quality scores from the unquantised model | Corrected | Quality subtracts a fixed, hand-set penalty per quant format (for example Q4_K_M -5, NVFP4 -3). Nothing is measured on the file | [V] https://github.com/AlexsJones/llmfit/blob/HEAD/docs/how-it-works.md |
| whichllm: 6.9k stars, MIT | Confirmed | 6,935 stars, MIT, pushed 7 Dec 2026 | [V] https://github.com/Andyyyy64/whichllm |
| whichllm behaves the same way | Corrected | Benchmark scores multiplied by a per-format penalty, with 2 overrides backed by perplexity measurements. Nothing measured by the tool | [V] https://github.com/Andyyyy64/whichllm |
| NVIDIA playbooks issues #125 "Nemotron NVFP4 very confused" and #115 looping gibberish | Corrected | Wrong repository. Both are in eugr/spark-vllm-docker. #125 is about Nemotron-3-Super NVFP4 (closed). #115 is about Qwen3-Coder-Next looping, not Nemotron (open). Related NVFP4 issues in NVIDIA/dgx-spark-playbooks are #76 and #89 | [V] https://github.com/eugr/spark-vllm-docker/issues/125, https://github.com/eugr/spark-vllm-docker/issues/115, https://github.com/NVIDIA/dgx-spark-playbooks/issues/76 |
| llama.cpp discussion #16578 includes requests for accuracy alongside speed | Confirmed | "Performance of llama.cpp on NVIDIA DGX Spark", Show and tell, 14 Oct 2025. A commenter asked for accuracy; the author later added AIME25 results | [V] https://github.com/ggml-org/llama.cpp/discussions/16578 |
| A paid newsletter ranks GGUF quants by KL divergence; a reader asks for an open harness | Corrected in part | Most likely localbench on Substack: GGUF KLD rankings, and a reader asks whether the harness can be downloaded. Whether it is paid could not be confirmed | [V] https://localbench.substack.com/p/gguf-benchmark-methodology; paid status [S] |
| Forum disputes over NVFP4, AutoRound INT4 and AWQ with only anecdotes | Confirmed, wording softened | Opinions without measurements; "disputes" overstates it | [V] https://forums.developer.nvidia.com/t/collecting-eval-results-for-spark-sized-quants-of-models/366314; other threads [S] https://forums.developer.nvidia.com/t/we-unlocked-nvfp4-on-the-dgx-spark-20-faster-than-awq/361163 |
| A forum thread collects quant evaluations | Confirmed | NVIDIA Developer Forums, DGX Spark, first post 12 Apr 2026, links DanTup/spark-evals | [V] same thread |

## Competitors table

| Claim | Result | Value on 18 December 2026 | Source |
|---|---|---|---|
| alleyxd/quantpicker: 8 stars, MIT, GGUF only | Confirmed | 8 stars, MIT, pushed 16 Dec 2026. Compares against Q8_0, not BF16 | [V] https://github.com/alleyxd/quantpicker |
| riscoss63/servseal: 1 star, MIT | Confirmed | 1 star, MIT, pushed 15 Sep 2026 | [V] https://github.com/riscoss63/servseal |
| servseal ships one GPT-2 reference | Corrected | Two seals: GPT-2 and Qwen3-0.6B. The README mentions only GPT-2 | [V] https://github.com/riscoss63/servseal/tree/HEAD/reference-seals |
| servseal's README says top-k logprobs lose about half the signal | Confirmed, narrower | The statement is about one serving change (a top-p setting), not quant loss in general | [V] https://github.com/riscoss63/servseal |
| exllamav3 eval scripts: 2.0k stars, MIT | Confirmed | 2,015 stars, MIT, pushed 17 Dec 2026 | [V] https://github.com/turboderp-org/exllamav3 |
| What exllamav3's quant benchmark compares was not confirmed | Now answered | `compare_q.py` was removed on 23 Jul 2026 and replaced by `eval/qbench.py`: full-vocabulary KLD of EXL3, GGUF and Transformers-loadable formats against cached BF16 logits, with a noise floor | [V] https://github.com/turboderp-org/exllamav3/blob/master/eval/qbench.py |
| llama.cpp built-in KL tool: GGUF only [I] | Confirmed | Now [V]: llama.cpp only; full-vocabulary base logits file of 11 to 37 GiB | [V] https://github.com/ggml-org/llama.cpp/tree/master/tools/perplexity |
| sparkDash quality bench: 1.0k stars | Confirmed, licence added | MiaAI-Lab/sparkDash, 1,004 stars, Apache-2.0 | [V] https://github.com/MiaAI-Lab/sparkDash |
| sparkDash runs GSM8K and MMLU on the Spark | Corrected | Quality bench v2 (v2.90.0, 12 Nov 2026) also has a Fidelity category: per-token logprobs on about 34k tokens via vLLM `prompt_logprobs` against a pinned reference run, with top-1 agreement and noise floors. Direct prior art on the Spark | [V] same repository |
| DanTup/spark-evals: 51 stars, four models | Confirmed in part | 51 stars, no licence, pushed 23 Aug 2026. Current board: 3 base models plus one FP8 variant; a legacy board has about 25 more rows | [V] https://github.com/DanTup/spark-evals |
| No open set of results across formats was found | Corrected | quantgap publishes a leaderboard (GGUF so far) and localbench publishes GGUF KLD tables. No open set across GGUF, NVFP4, AWQ, AutoRound, EXL3 and MLX was found. See [competitors.md](competitors.md) | [V] https://github.com/saqlain2204/quantgap |

## PLAN.md

| Claim | Result | Value on 18 December 2026 | Source |
|---|---|---|---|
| The two tools that tried the idea have 8 stars and 1 star | Corrected | Also quantgap (1 star, created 10 Nov 2026) and Quantdiff (0 stars) | [V] https://github.com/saqlain2204/quantgap, https://github.com/MadhankumarAI/Quantdiff |
| A speed benchmark with 796 stars | Could not verify the exact count | Most likely eugr/llama-benchy, 797 stars, MIT. Identification is a guess | [V] stars https://github.com/eugr/llama-benchy; identification [W] |
| A "which model fits" tool with 6.9k | Confirmed | whichllm, 6,935 | [V] https://github.com/Andyyyy64/whichllm |
| Servers return only the few most likely tokens, losing about half the signal | Corrected | vLLM returns 20 by default and the full vocabulary with `--max-logprobs -1`; SGLang up to the vocabulary; TensorRT-LLM 100. The "half" figure is servseal's, for a different case | [V] [technical-server-logprobs.md](technical-server-logprobs.md) |
| One Spark holds a BF16 27-35B model; two hold FP8 or BF16 of 100B-class models | Not checked against hardware | Weights only: 35B at 2 bytes is about 70 GB; 120B at 2 bytes is about 240 GB, near the 256 GB of two machines before KV cache, so BF16 at 100B-class is tight and FP8 is the safe case | [I] |

## Off-topic items

The "Evidence for the alternatives" section of the old RESEARCH.md supports PLAN's fallback projects, not this one. The audio-skill items (video skills, Claude Code voice issues) belong to the coding-agent skill projects. They were checked for accuracy only.

| Claim | Result | Value on 18 December 2026 | Source |
|---|---|---|---|
| claude-video 23.8k | Confirmed | 23,859, MIT | [V] https://github.com/bradautomates/claude-video |
| ffmpeg-skill 17.2k | Corrected | 17,569, MIT | [V] https://github.com/kajisho5/ffmpeg-skill |
| Claude Code issue #91870 asks for local transcription | Corrected | #91870 is about extensibility ("Mods"). No transcription issue matching the claim was found; nearest is #105771 | [V] https://github.com/anthropics/claude-code/issues/91870 |
| Voice requests #104372 (31) and #108890 (29) | Confirmed | 31 and 29 reactions | [V] https://github.com/anthropics/claude-code/issues/104372 |
| watch-skill 677, music-skill 466, podwise-cli 423 | Corrected in part | oxbshw/watch-skill 680; music-skill is owoevan-dev/music-skill, 472; hardhackerlabs/podwise-cli 423 | [V] https://github.com/oxbshw/watch-skill |
| No audio skill above about 700 stars | Corrected in part | bitwize-music-studio/claude-ai-music-skills has 778. Whether a music skill counts as an "audio skill" is a judgement for that project | [V] https://github.com/bitwize-music-studio/claude-ai-music-skills |
| Argilla 5.2k, authors moved on | Confirmed | 5,236, Apache-2.0 | [V] https://github.com/argilla-io/argilla |
| databricks/lilac 1.07k archived | Confirmed | 1,066, archived 25 Jul 2025 | [V] https://github.com/databricks/lilac |
| huggingface/aisheets 1.7k archived 15 Dec 2026 | Confirmed | 1,658 | [V] https://github.com/huggingface/aisheets |
| transformerlab-app 5.2k AGPL archived 13 Dec 2026 | Confirmed | 5,197 | [V] https://github.com/transformerlab/transformerlab-app |
| Kiln 5.3k, desktop app source-available | Confirmed | 5,343; `app/` under a desktop EULA | [V] https://github.com/Kiln-AI/Kiln |
| easy-dataset 15.2k AGPL, lag issues #694 and #734 | Confirmed | 15,184 | [V] https://github.com/ConardLi/easy-dataset/issues/694 |
| LlamaFactory: 289 format-error issues | Confirmed for one query | 289 for one search; 142 to 833 for others | [V] https://github.com/hiyouga/LlamaFactory |
| jev-curate 118, json-table-editor 70, jsonl-gazelle 45 | Confirmed | Same | [V] https://github.com/AkashPriyadarshii/jev-curate |
| taggui 1.4k, GPL, no push since Oct 2025, issues #388 #321 #317 | Confirmed | 1,374, GPL-3.0, last push 11 Oct 2025 | [V] https://github.com/jhc13/taggui |
| BooruDatasetTagManager 1.9k, VisionCaptioner 120 | Confirmed | 1,948 and 120 | [V] https://github.com/starik222/BooruDatasetTagManager, https://github.com/Brekel/VisionCaptioner |

## Could not verify

- Whether localbench is paid.
- The exact project behind "796 stars".
- Why Transformer Lab and AI Sheets were archived.
- A Claude Code issue about local transcription with word-level timestamps.
