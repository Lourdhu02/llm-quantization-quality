# 0003. Version the fingerprint format separately from the tool

- Status: Accepted (2026-12-19)
- Date: 2026-12-18
- Deciders: Lourdhu02

## Context

PLAN calls for a versioned prompt set and for fingerprints that others download and compare against. Fingerprints will outlive tool releases, and results are only comparable when they used the same reference and prompts.

## Decision

- The fingerprint file carries its own `MAJOR.MINOR` format version, defined in [FINGERPRINT-FORMAT.md](../FINGERPRINT-FORMAT.md).
- Fingerprints, prompt sets and results are released separately from the tool.
- The format is data only; pickle and other formats that run code on load are rejected.

## Consequences

- A tool release does not invalidate published fingerprints, and new fingerprints do not need a tool release.
- Each tool release must state which format versions it reads, and old readers stay for a deprecation period ([RELEASES.md](../RELEASES.md)).
- Two version numbers (format and prompt set) must be shown with every result.

## Alternatives considered

- Tie the format to the tool version: every tool release would force users to check whether old fingerprints still load.
- Unversioned files: no safe way to change fields later.
