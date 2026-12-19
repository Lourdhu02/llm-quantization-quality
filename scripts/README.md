# scripts

Maintainer helper scripts will live here, for example applying [.github/labels.yml](../.github/labels.yml) and preparing data releases. None exist yet.

Rules:

- Scripts are not part of the package and are not installed.
- Each script states at the top what it changes and whether it needs network access.
- No script stores credentials; tokens come from the environment.
- Scoring logic never lives here; it belongs in [src/quantkld/compare/](../src/quantkld/compare/README.md).
