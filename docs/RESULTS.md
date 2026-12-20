# Results

**Status: Draft, revised after research on 18 December 2026.** There are no published results yet. PLAN aims for reference fingerprints for about six models and about 60 measured quants at launch, shown in a table at the top of the README and on a static results page.

## What a result is

One quant of one model, served on one server, compared with one fingerprint. A result is a JSON file written by `quantkld compare`, submitted by pull request and validated in CI. It is never a number typed into the README by hand. Metrics and the valid-run rules are in the [comparison spec](specs/comparison-spec.md); file locations are in [results/](../results/README.md).

## Required metadata

| Field | Why |
|---|---|
| Model id and revision | Must match the fingerprint |
| Quant format | FP8, NVFP4, AWQ, GPTQ, AutoRound or GGUF in v0.1; EXL3 and MLX wait for a server path ([ADR 0009](adr/0009-supported-servers-v0-1.md)) |
| Quant source | Repository id and revision, or file name and SHA-256, so others can get the same file |
| Quant settings | Bits, group size, method and calibration data where known |
| Server name and version | Different servers may report probabilities differently |
| Adapter mode | `prompt` or `per_position` |
| k and coverage | Results are compared only at the same k; coverage shows how many reference ids the server reported |
| Server settings | Context length, KV cache data type, batch size, parallel layout |
| Hardware | Accelerator, count, and driver or runtime version |
| Fingerprint id and checksum | Which reference it was compared with |
| Prompt-set version | Results from different versions are not compared |
| Tool version | Which scoring code produced the numbers |
| Date measured | For currency |
| Submitter | GitHub handle, for credit |

Endpoint URLs, API keys and host names are not included.

## Status of a result

| Status | Meaning |
|---|---|
| Reference | Measured by the maintainer |
| Reproduced | Two independent runs agree within the tolerance in force for that prompt-set version |
| Submitted | Passed CI validation and review, not yet reproduced |
| Retracted | Kept in the data with the reason, hidden from the main table |

The tables show the status of every row.

## Reproduction rule

- A number is published only if someone else can rerun it from the published fingerprint, the prompt-set version, the tool version and the quant source.
- A result whose quant cannot be obtained, such as a private file, is not published.
- Two runs "agree" when their mean KLD 95% intervals overlap ([comparison spec](specs/comparison-spec.md#noise-floor)). Until the fingerprint's noise floor is measured, no result is marked Reproduced.
- A result whose interval overlaps the fingerprint's noise floor is shown as "indistinguishable from reference", not ranked.
- Partial or invalid runs are not accepted.

## Submitting

1. Run the tool against a published fingerprint.
2. Add the result file in a pull request. Use one pull request per model.
3. CI validates the schema, checksums and versions. It runs with read-only permissions and does not execute anything from the submission.
4. The maintainer reviews as described in [MAINTAINING.md](MAINTAINING.md) and decides whether to publish, as [GOVERNANCE.md](../GOVERNANCE.md) sets out.

Until the first fingerprint is published, the result submission issue form collects interest and metadata only. The result file format is described by [schemas/result-0.schema.json](../schemas/result-0.schema.json); `quantkld validate` applies the schema and the rules above.

## Licence of result data

Proposed: result files and tables are released under CC-BY-4.0, separate from the Apache-2.0 code. quantgap uses the same split. [V] https://github.com/saqlain2204/quantgap This needs the maintainer's decision before the first data release.

## Corrections

- Anyone can question a result with the result submission issue form or an issue labelled `area/results`.
- If a result is wrong, it is retracted with a reason and, where possible, replaced by a corrected result. Rows are never silently deleted or edited.
- If a scoring bug affects published results, all affected results are recomputed or marked, and the data release notes list them.
- Corrections are listed in the data release notes. See [RELEASES.md](RELEASES.md).
