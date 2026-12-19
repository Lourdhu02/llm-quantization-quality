<!-- Title: Conventional Commits format, for example "fix(servers): read llama.cpp top logprobs". It becomes the squash commit. -->

## Problem

Link the issue (`Fixes #123`) or describe the problem. Features need an issue labelled `status/accepted`.

## Change

What this changes, in a few sentences.

## Verification

The commands you ran and their results. For adapter changes, name the server and version you tested against.

## Compatibility

- [ ] No change to the fingerprint format, prompt set, scoring or result schema.
- [ ] Or: this changes one of them, and the ADR is linked here: <!-- docs/adr/NNNN-... -->

Does this change CLI options or output? Does it affect existing published results?

## Checklist

- [ ] I read [CONTRIBUTING.md](../CONTRIBUTING.md).
- [ ] The change is focused on one problem.
- [ ] Tests cover the change as [docs/TESTING.md](../docs/TESTING.md) requires.
- [ ] Documentation and `CHANGELOG.md` are updated where users will notice.
- [ ] No credentials, endpoint URLs, model weights, private prompts or employer material.
- [ ] Any result or fingerprint respects the model's licence ([docs/MODEL-LICENSING.md](../docs/MODEL-LICENSING.md)).
