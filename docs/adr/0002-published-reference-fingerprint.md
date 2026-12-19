# 0002. Compare quants with a published reference fingerprint

- Status: Proposed, pending the week-38 test
- Date: 2026-12-18
- Deciders: Lourdhu02

## Context

Measuring a quant's quality loss needs the full-precision model loaded. One Spark holds that for mid-size models (27-35B); two hold it for 100B-class models, which most people cannot load at all ([PLAN.md](../../PLAN.md)). Tools that estimate quality today use scores from the unquantised model [V], and no open set of results across formats was found ([RESEARCH.md](../../RESEARCH.md)).

## Decision

The maintainer records the full-precision model's token probabilities on a fixed prompt set and publishes that record as a reference fingerprint. Anyone compares their own quant against the fingerprint on any hardware, without the reference weights.

This becomes Accepted only if the week-38 test shows that at least the planned servers return token probabilities that can be compared.

## Consequences

- Users need only enough hardware for the quant, not the full-precision model.
- The project depends on servers returning logprobs in a usable form. Servers return only the few most likely tokens, which may lose about half the signal (PLAN risks; servseal README [V]).
- Fingerprints become a published artefact with their own format and versions ([ADR 0003](0003-versioned-fingerprint-format.md)) and licence checks ([MODEL-LICENSING.md](../MODEL-LICENSING.md)).
- A small probability difference does not prove equal task quality, and the results must say so.

## Alternatives considered

- Task benchmarks such as GSM8K and MMLU: already run on the Spark by sparkDash [V], and they need the user to run full evaluations.
- llama.cpp's built-in KL tool: GGUF only [I], so it cannot compare across formats.
- If the test fails, PLAN's stop rule applies and one of its alternative projects is built instead.

## Research note, 18 December 2026

- quantgap, created on 10 November 2026, already publishes small reference "packs" that anyone scores a quant against without the reference weights. The design here is no longer new; the project's distinct contribution is references for 100B-class models and cross-format tables measured on live servers. See [competitors.md](../research/competitors.md).
- The "about half the signal" risk came from servseal and describes a different case. Top-k with a tail bucket gives a lower bound on KLD ([ADR 0007](0007-top-k-kld-metric.md)).
- Acceptance still depends on the week-38 test, now scoped by [ADR 0009](0009-supported-servers-v0-1.md).
