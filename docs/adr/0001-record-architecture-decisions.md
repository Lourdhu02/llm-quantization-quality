# 0001. Record architecture decisions

- Status: Accepted
- Date: 2026-12-18
- Deciders: Lourdhu02

## Context

This project publishes data that others compare against: fingerprints, prompt sets and results. A change to any of them can make old and new results incomparable. Users and submitters need to see why the format, scoring or policy is what it is, and when it changed.

## Decision

Record significant decisions as numbered ADRs in `docs/adr/`, using the template in `0000-template.md` and the process in [README.md](README.md) and [GOVERNANCE.md](../../GOVERNANCE.md).

## Consequences

- Changes to the fingerprint format, prompt set, scoring and results policy need an ADR before merge.
- Decisions taken from PLAN.md before the week-38 test start as Proposed and are accepted or rejected once the test gives evidence.
- ADRs are never deleted. A reversed decision is marked Superseded.

## Alternatives considered

- Decisions in issue comments only: hard to find later and easy to lose when issues are closed.
