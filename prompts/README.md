# prompts

Published prompt sets will live here, one folder per version. There are no prompts yet.

Implements: [docs/specs/prompt-set-spec.md](../docs/specs/prompt-set-spec.md).

## Layout (planned)

| Path | Content |
|---|---|
| `core-1/README.md` | Version notes and group counts |
| `core-1/SOURCES.md` | Source, author and licence of every prompt |
| `core-1/code/` | Prompts `code-NNN` |
| `core-1/chat/` | Prompts `chat-NNN` |
| `core-1/tool_call_json/` | Prompts `tool_call_json-NNN` |
| `core-1/long_document/` | Prompts `long_document-NNN` |

## Rules

- A version folder is never edited after release. Any change makes a new version (`core-2`) and needs an ADR.
- Every prompt has a source and licence entry in `SOURCES.md`. Allowed licences: public domain, CC0-1.0, CC-BY-4.0, MIT, Apache-2.0, BSD. No share-alike, non-commercial or unclear licences.
- Prompts written for the project are released under CC-BY-4.0.
- No private, employer or personal data. No secrets, even fake-looking ones, in code prompts.
- File names are `<group>-<NNN>` with three-digit numbers, in scoring order.
