# 0005. Results feed the Local Coding Agent Diagnostics table

- Status: Accepted
- Date: 2026-12-18
- Deciders: Lourdhu02

## Context

PLAN states that the results feed the Local Coding Agent Diagnostics table, a sibling project by the same maintainer, and that each project links to the other.

## Decision

Published results from this project are available to Local Coding Agent Diagnostics, and both READMEs link to each other once both are public.

## Consequences

- The result file schema is a contract for another project. Changes to it follow the versioning rules in [RELEASES.md](../RELEASES.md).
- The other project can show a quant's measured distance from full precision next to how coding agents behave on it. Neither project claims that one number explains the other.
- How the data is passed (a published file, a data release or a copy) is decided when both projects have a working first version.

## Alternatives considered

- Keep the projects separate: each would have smaller tables and less reason to visit.
