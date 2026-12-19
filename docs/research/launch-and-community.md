# Launch and community

Checked on 18 December 2026. Reddit pages could not be fetched; Reddit findings are `[S]` or `[W]`, and post scores come from an archive of r/LocalLLaMA posts that ends on 4 March 2026.

## Where quant users gather

| Venue | Promotion rules | Notes | Source |
|---|---|---|---|
| r/LocalLLaMA | Rule 4 "Limit Self Promotion": a 1-in-10 guideline, and affiliation must be disclosed. Bans low-effort posts and mostly machine-written copy | New accounts need karma to post. A May 2026 article says automod thresholds were added and Rule 4 was the most broken rule. Member count not seen | [S][W] https://r.datuan.dev/r/LocalLLaMA/wiki/index; [V] https://ai-radar.it/article/qualita-e-controllo-le-nuove-regole-di-r-localllama-migliorano-il-dibattito |
| Reddit sitewide | Secondary sources describe the 10% ratio as a rule of thumb; subreddit rules come first | Official help pages returned 403 | [S][W] https://redship.io/glossary/reddit-self-promotion-rules |
| Hugging Face Hub | Content policy treats spam, including advertising, as abuse, and bans manipulating Hub metrics | Model discussions, community blog and Posts carry quant comparisons; bartowski published KLD comparisons on the community blog | [V] https://huggingface.co/content-policy, https://huggingface.co/blog/bartowski/llama4-scout-off |
| llama.cpp Discussions | "Show and tell" category; GitHub's general guidelines apply | Quant-tool posts there drew few replies in 2026 (for example #31549) | [V] https://github.com/ggml-org/llama.cpp/discussions, https://github.com/ggml-org/llama.cpp/discussions/31549 |
| NVIDIA Developer Forums, DGX Spark / GB10 | Code of conduct lists "Advertising, promotion or solicitation" as prohibited; the pinned welcome post says nothing on promotion | Active quant and benchmark threads; "Introducing the Spark Arena", a text post with links, drew 19+ mostly positive replies | [V] https://forums.developer.nvidia.com/t/nvidia-developer-community-code-of-conduct/65771, https://forums.developer.nvidia.com/t/introducing-the-spark-arena/360319 |
| Hacker News, Show HN | Something people can try, made by the poster; no blog posts or landing pages; do not ask friends to upvote | Results-only posts go as ordinary submissions | [V] https://news.ycombinator.com/showhn.html |
| vLLM forum | Has a Benchmarking category | Guidelines page not read | [V] https://discuss.vllm.ai/ |

## How comparable work launched

| Launch | Venue and date | Result | Pattern | Source |
|---|---|---|---|---|
| KL divergence tests of quants | r/LocalLLaMA, 22 Nov 2023 | Score 184 | Self post, chart first, then per-quant bullets | [V] archive https://www.reddit.com/r/LocalLLaMA/comments/1816h1x/ |
| Unsloth Dynamic 2.0 with KLD | r/LocalLLaMA, 24 Apr 2025 | Score 268 | Headline claim, inline tables, link to method | [V] archive https://www.reddit.com/r/LocalLLaMA/comments/1k71mab/ |
| Qwen3.5-35B-A3B Q4 comparison | r/LocalLLaMA, 26 Feb 2026 | Score 433 | Goal in one line, KLD and PPL glossary, 9 tables | [V] archive https://www.reddit.com/r/LocalLLaMA/comments/1rfds1h/ |
| LocalScore | Show HN, 3 Apr 2025 | 124 points | What it is, "give it a try", links to site, video and repo | [V] https://news.ycombinator.com/item?id=43572134 |
| llmfit | Author's Show HN 17 Feb 2026: 1 point. Later link post 1 Mar 2026: 301 points | Timing and title mattered more than the Show HN tag | [V] https://news.ycombinator.com/item?id=47045434, https://news.ycombinator.com/item?id=47211830 |
| whichllm | Show HN, 15 May 2026 | 283 points | Link to GitHub, title states the use | [V] https://news.ycombinator.com/item?id=48146369 |
| localbench Gemma 4 KLD | HN, 7 Apr 2026 | 1 point | Results post without a tool | [V] https://news.ycombinator.com/item?id=47675338 |

Patterns [I]: posts that scored well led with a table or chart and a one-line goal, defined KLD briefly and linked the method. Tool posts that scored well led with one install line and one run line. A results post works on Reddit; Show HN needs something to try.

## Launch plan implied

1. Launch with tables, not with the tool: one post per venue with the cross-format table for one popular model, the method in three lines and the install line. [I]
2. r/LocalLLaMA: a self post with the table inline, affiliation stated in the first line, posted from an account with history in the subreddit. [I]
3. Show HN only once the CLI runs against a published fingerprint with one command. [I]
4. NVIDIA forums: post in the existing "collecting eval results" thread as a reply with data rather than a new promotional thread. [I]
5. Hugging Face: fingerprint dataset cards and a community blog article with the method. [I]
6. llama.cpp Discussions: post GGUF results in Show and tell and link the per-position mode. [I]
7. Position against quantgap openly: credit it, and say what this project adds (100B-class references, live servers, cross-format tables). [I]

## Package and command name

| Name | PyPI on 18 Dec 2026 | GitHub repositories with the name | Note |
|---|---|---|---|
| quantkld | Not found (HTTP 404); `quant-kld` also 404 | 0 | Recommended |
| quantfingerprint | 404 | 0 | Long |
| quantref | 404 | 5, all 0 stars | Possible |
| kldiff | 404 | 0 | Drops "quant" |
| quantdiff | Taken, a competing tool | 14 | Avoid |
| quantgap | Taken, a competing tool | 1 | Avoid |
| quantprobe | Taken | FedericoTs/quantprobe, 92 stars | Avoid |
| llm-quantization-quality | 404 | 2 small repositories | Repository name only |

Sources: `https://pypi.org/pypi/<name>/json` for each name [V], GitHub repository search [V].

`quantkld` is short, says what it measures, uses the term quant users already search for, and is distinct from quantdiff and quantgap. The name is not reserved; the maintainer registers it on PyPI before the first release. See [ADR 0010](../adr/0010-package-name-quantkld.md).

## Could not verify

- The r/LocalLLaMA rules page and member count, live.
- Reddit's official self-promotion help pages.
- Scores of Reddit posts after 4 March 2026.
- Whether NVIDIA's DGX Spark terms limit publishing benchmarks.
- Lobsters and the LocalLLaMA Discord were not checked.
