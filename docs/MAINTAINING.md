# Maintaining

How the maintainer, and later any triagers, handle issues, pull requests and result submissions.

## Labels

[.github/labels.yml](../.github/labels.yml) is the single source of truth for label names, colours and descriptions. Do not create labels in the GitHub interface. To apply the file to the repository, run for each entry:

```sh
gh label create "<name>" --color "<color>" --description "<description>" --force
```

`--force` updates an existing label. Delete GitHub's default labels that are not in the file (such as `bug`, `enhancement`, `question`) after the issue forms use the new names.

| Group | Labels | Meaning |
|---|---|---|
| Type | `type/bug`, `type/feature`, `type/docs`, `type/chore` | What kind of change. Every issue and pull request has exactly one. Drives release note sections. |
| Status | `status/needs-triage`, `status/needs-info`, `status/accepted`, `status/blocked` | Where an issue is. Issue forms add `status/needs-triage`. |
| Area | `area/fingerprint`, `area/formats`, `area/servers`, `area/comparison`, `area/results` | Which part of the project. Also used as commit scopes. |
| Other | `good first issue`, `help wanted`, `priority/high`, `breaking-change`, `security`, `duplicate`, `wontfix` | As named. `breaking-change` and `security` get their own release note sections. |

## Triage steps

For each issue with `status/needs-triage`:

1. If it is a question, move it to Discussions.
2. If it reports a vulnerability, hide or delete the details, ask the reporter to use [SECURITY.md](../SECURITY.md) and continue privately.
3. If it is a duplicate, label `duplicate`, link the original and close.
4. Set one `type/` label and at least one `area/` label.
5. If something needed to act is missing, label `status/needs-info` and say exactly what.
6. For features: compare with [ROADMAP.md](../ROADMAP.md). Label `status/accepted`, or `wontfix` with a reason, or leave open for discussion.
7. Add `good first issue` only if the issue states the done condition and the files involved. Add `help wanted` if the maintainer will not do it soon.
8. Remove `status/needs-triage`.

## Response targets

Targets, not guarantees:

| Item | Target |
|---|---|
| Triage a new issue | 7 days |
| First review of a pull request | 14 days |
| Reply after a contributor updates a pull request | 7 days |
| Acknowledge a security report | 7 days |
| First review of a result submission | 14 days |

If the maintainer will miss targets for more than a few weeks, follow the continuity notice in [GOVERNANCE.md](../GOVERNANCE.md).

## Closing and stale issues

- There is no stale bot.
- Issues with `status/needs-info` and no reply for 30 days are closed with a comment. The reporter can reopen with the missing information.
- `good first issue` claims lapse after 14 days without a pull request.
- Accepted issues stay open until done or until the roadmap changes; if the roadmap changes, close with a link to the ADR.
- Always give a reason when closing, including for `wontfix`.

## Duplicates

Search open and closed issues before triage. Keep the issue with the better reproducer or discussion open, even if it is newer. Close the other with `duplicate` and a link, and copy any new information across.

## Reviewing pull requests

- Title follows Conventional Commits; edit it if needed before squash merge.
- Linked issue is `status/accepted` for features.
- CI passes. Tests cover the change as [TESTING.md](TESTING.md) requires.
- Changes to the fingerprint format, prompt set or scoring have an ADR.
- `CHANGELOG.md` is updated for user-visible changes.
- No credentials, weights, private data or employer material.

## Reviewing result submissions

Follow [RESULTS.md](RESULTS.md). In short:

1. CI validation passes. Do not run code from the pull request locally to check it.
2. All required metadata is present and the quant can be identified exactly.
3. The fingerprint, prompt-set and tool versions are current or still supported.
4. The model licence allows publication ([MODEL-LICENSING.md](MODEL-LICENSING.md)).
5. The result is plausible next to other results for the same model. If it is surprising, ask for a second run or reproduce it before merging.
6. Apply the status the result has earned and merge, or explain what is missing.
