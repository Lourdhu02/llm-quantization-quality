# tests/fixtures

Recorded data used by tests. Nothing here is generated at test time.

| Planned folder | Content |
|---|---|
| `servers/<server>/<version>/` | One recorded reply per request type, with the request settings beside it |
| `fingerprints/` | Tiny hand-made fingerprints (a few positions) for reader, writer and scoring tests |
| `golden/` | Expected report and result outputs |

Rules:

- Remove API keys, host names and anything private before committing. Use public test prompts only.
- Name server fixtures after the server and version that produced them. Keep old versions while they are supported.
- No model weights, real fingerprints or files over 1 MB.
