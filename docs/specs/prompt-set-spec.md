# Prompt-set spec

**Status: Draft, v0.1, 18 December 2026.**

## Composition of `core-1`

| Group | Prompts | Target scored positions | Content |
|---|---:|---:|---|
| `code` | 60 | 15,000 | Source files and diffs in Python, TypeScript, Rust, Go, C and shell |
| `chat` | 60 | 12,000 | Multi-turn conversations; only assistant turns are scored |
| `tool_call_json` | 60 | 9,000 | Tool definitions, calls and JSON results in common chat-template shapes; only the model's turns are scored |
| `long_document` | 8 | 24,000 | Documents of 4,000 to 8,000 tokens; all content tokens scored |
| **Total** | **188** | **60,000** | |

Targets are counted with the reference tokenizer and may vary by 20% between models. *Provisional* until the week-38 test shows how long a run takes.

Reasons: quantgap uses 160 texts and about 80,000 positions; localbench about 250,000 tokens; NVIDIA 300 prompts of 512 positions ([technical-metrics.md](../research/technical-metrics.md)). [V] About 60,000 positions keeps a fingerprint near 31 MB at 64 alternatives ([technical-fingerprint-files.md](../research/technical-fingerprint-files.md)). [I]

## What a prompt is

- Text plus role structure for chat and tool prompts.
- The reference recorder applies the model's chat template once and stores the resulting token ids and a score mask in the fingerprint. The quant side never applies a template.
- Special tokens and role markers are never scored.

## Licences

- Each prompt records its source URL, author or project, and licence identifier.
- Allowed: public domain, CC0-1.0, CC-BY-4.0, MIT, Apache-2.0, BSD. Prompts written by the project are released under CC-BY-4.0.
- Not allowed in `core-1`: share-alike licences (to keep one licence for the set), non-commercial licences, unclear or missing licences, private or employer material, model-generated text whose terms restrict reuse.
- `prompts/core-1/SOURCES.md` will list every source and its attribution.

## Contamination

Models may have seen public texts in training. This does not bias a comparison between two versions of the same model on the same text, because both saw it equally. [V] https://github.com/saqlain2204/quantgap/blob/main/docs/method.md The set is a ruler, not an exam.

## Versioning

- A prompt set is named `<name>-<integer>`, starting at `core-1`.
- Any change to any prompt's text, order, roles, score mask rules or group assignment makes a new integer version. There are no minor versions.
- Results are compared only within one prompt-set version.
- A prompt-set version is published once and never edited. Its SHA-256 is recorded in every fingerprint and result.
- A new version needs an ADR and new fingerprints for every model it is used with.

## Files (planned)

| Path | Content |
|---|---|
| `prompts/core-1/README.md` | Version notes and group counts |
| `prompts/core-1/<group>/` | One file per prompt, named `<group>-<NNN>` |
| `prompts/core-1/SOURCES.md` | Source, author and licence per prompt |

See [prompts/README.md](../../prompts/README.md).
