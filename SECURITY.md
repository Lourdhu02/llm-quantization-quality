# Security policy

## Supported versions

No version has been released yet.

| Version | Supported |
|---|---|
| Unreleased `main` | Best effort; reports welcome |
| `0.x` after the first release | Latest minor release only |

The release that introduces a support window will update this table. See [docs/RELEASES.md](docs/RELEASES.md).

## Reporting a vulnerability

Report privately. Do not open a public issue, discussion or pull request.

- Preferred: [GitHub private vulnerability reporting](https://github.com/Lourdhu02/llm-quantization-quality/security/advisories/new), once the repository is public and the feature is enabled.
- Email: [b.lourdhuraju1234@gmail.com](mailto:b.lourdhuraju1234@gmail.com).

Include the affected version or commit, the steps to reproduce, the impact you expect and whether you want to be credited. Never send real API keys or private prompts; use placeholders.

## What happens next

Targets, not guarantees, for a solo maintainer:

| Step | Target |
|---|---|
| Acknowledge the report | 7 days |
| Initial assessment and severity | 14 days |
| Fix released or advisory published | 90 days from the report |

The maintainer agrees a disclosure date with the reporter, publishes a GitHub security advisory with the fixed version and credits the reporter unless they ask otherwise. If a fix needs more than 90 days, the reporter is told why and a new date is agreed.

## Threats specific to this project

These are design requirements for every change; version 0.1.0.dev0 implements them.

- **Untrusted fingerprint and result files.** Fingerprints and result files come from the internet and from pull requests. The tool must read them as plain data, check their declared size and format version before loading, and reject anything else. See [docs/FINGERPRINT-FORMAT.md](docs/FINGERPRINT-FORMAT.md).
- **No pickle, ever.** The tool, the recorder and CI never deserialise pickle files or formats that can run code when loaded, including `torch.load` without `weights_only`, `joblib` and NumPy object arrays. A fingerprint or submission in such a format is rejected, not converted.
- **Model server endpoints.** The tool sends the prompt set to whatever endpoint the user gives it. It does not follow redirects from a model server, and the user should know that a hosted endpoint receives every prompt.
- **API keys.** Keys are read from the environment, never accepted as a value inside a fingerprint or result file, and never written to reports, logs or submissions. Endpoint URLs are never written to result files, and `quantkld validate` rejects a result that contains a URL or a local path.
- **Result submissions in CI.** Validation of submitted results runs on `pull_request`, not `pull_request_target`, with read-only permissions and no secrets.
- **Release artefacts.** Packages are published from a tagged GitHub Actions run through PyPI trusted publishing, with a build provenance attestation. A package that does not verify against this repository is not ours.

## Out of scope

- Vulnerabilities in inference servers (vLLM, llama.cpp, SGLang, MLX servers, Ollama) or in model files. Report those to the project concerned.
- Model behaviour, such as a quant giving harmful answers. That is a quality question, not a vulnerability here.
