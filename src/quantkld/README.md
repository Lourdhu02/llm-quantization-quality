# quantkld

The planned Python package. One subfolder per module, as mapped in [docs/ARCHITECTURE.md](../../docs/ARCHITECTURE.md#folders-and-modules). No code yet.

| Subfolder | Responsibility | Spec |
|---|---|---|
| [promptset/](promptset/README.md) | Load and check prompt-set versions | [prompt-set-spec.md](../../docs/specs/prompt-set-spec.md) |
| [servers/](servers/README.md) | One adapter per server family | [server-adapter-contract.md](../../docs/specs/server-adapter-contract.md) |
| [recorder/](recorder/README.md) | Record reference fingerprints and noise floors | [comparison-spec.md](../../docs/specs/comparison-spec.md#recording-rules-for-the-reference) |
| [fingerprint/](fingerprint/README.md) | Read, write and verify fingerprint files | [FINGERPRINT-FORMAT.md](../../docs/FINGERPRINT-FORMAT.md) |
| [compare/](compare/README.md) | Compute metrics and decide whether a run is valid | [comparison-spec.md](../../docs/specs/comparison-spec.md) |
| [report/](report/README.md) | Result files, tables and the static page | [RESULTS.md](../../docs/RESULTS.md) |
| [cli/](cli/README.md) | The `quantkld` command | [cli-spec.md](../../docs/specs/cli-spec.md) |

Dependency direction: `cli` uses every other module; `recorder` and `compare` use `servers`, `fingerprint` and `promptset`; `report` uses `fingerprint` for checksums only. `servers` depends on nothing else in the package.

Naming rules: module and file names are lower case with underscores; one public entry point per module, listed in that module's README once it exists.
