# tests/unit

Unit tests for each module in [src/quantkld/](../../src/quantkld/README.md), plus golden-file tests for the fingerprint reader and writer and the report.

Covers: [comparison-spec.md](../../docs/specs/comparison-spec.md) arithmetic on hand-written inputs (including the lower-bound property and the tail rule), fingerprint format and checksum checks, prompt-set version checks, result validation, exit codes.

Naming: `test_<module>_<topic>`. Floating-point checks state absolute and relative tolerances and the reason ([docs/TESTING.md](../../docs/TESTING.md)).
