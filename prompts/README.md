# prompts

Published prompt sets live here, one folder per version. `core-1` does not exist yet. [example-1/](example-1/README.md) is a tiny synthetic set for tests and examples only; it is never used for published fingerprints or results.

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
- File names are `<group>-<NNN>.json` with three-digit numbers, in scoring order.

## Prompt file format

Each prompt is one UTF-8 JSON object:

| Field | Meaning |
|---|---|
| `id` | Same as the file name without `.json` |
| `group` | Same as the folder: `code`, `chat`, `tool_call_json` or `long_document` |
| `kind` | `text` (all content tokens scored) or `chat` (only assistant turns scored) |
| `text` | The text, for `kind: text` |
| `messages` | List of `{"role", "content"}` objects, for `kind: chat`; roles are `system`, `user`, `assistant` and `tool` |
| `tools` | Optional list of tool definitions passed to the chat template |
| `source` | Where the text comes from |
| `licence` | One of the allowed licence identifiers |

The prompt-set SHA-256 is computed from the canonical JSON of every prompt file (sorted keys, no whitespace) and its path, so line endings and formatting do not change it.
