# Releases and support

No version has been published yet. This is the policy for the tool and for its data.

## Two things are released

| What | Versioned by | Where |
|---|---|---|
| The tool (Python package and CLI) | Semantic Versioning, tags `vX.Y.Z` | PyPI and GitHub Releases |
| Fingerprints, prompt sets and results | Their own versions, see below | Planned: data releases separate from tool releases |

Fingerprint data files are versioned separately from the tool. A new tool release does not change existing fingerprints, and a new fingerprint does not need a tool release. Each fingerprint carries a format version and a prompt-set version ([FINGERPRINT-FORMAT.md](FINGERPRINT-FORMAT.md)), and each tool release states which format versions it reads. Where data releases are hosted is an open question in [ARCHITECTURE.md](ARCHITECTURE.md).

## Versioning the tool

Use Semantic Versioning. Before `1.0.0`, incompatible changes may occur in a new minor version and are called out in release notes. After `1.0.0`, incompatible public behaviour needs a major version unless a documented deprecation path applies.

The public contract is the CLI commands and options, the result file schema, the fingerprint format versions the tool reads, documented configuration and the supported servers. Define and test these before `0.1.0`.

## Release candidates

Publish a release candidate when the fingerprint format, result schema or supported servers change, and before `0.1.0` and `1.0.0`. Tag candidates `vX.Y.Z-rc.N`; the package version is the PEP 440 form `X.Y.ZrcN`. Candidates go to PyPI as pre-releases and are installed only when asked for.

## Release checklist

1. Open a release issue listing the changes and any open `priority/high` or `security` issues.
2. Check that CI passes on `main` on all platforms and Python versions.
3. Run the live tests by hand against each supported server and record the server versions in the release issue.
4. Review dependency updates and licences of new dependencies.
5. Move `Unreleased` entries in `CHANGELOG.md` under the new version with today's date. Add migration notes for breaking changes.
6. Set the version in `pyproject.toml`, run `uv lock` and merge the release pull request.
7. Tag the merge commit with `vX.Y.Z` and push the tag. The release workflow builds, attests and publishes.
8. Verify the published package: install it into a clean environment with `uv tool install` and run a fingerprint comparison against a fixture or a small live server.
9. Verify the attestation with `gh attestation verify <file> --repo Lourdhu02/llm-quantization-quality`.
10. Publish GitHub release notes from `.github/release.yml` categories, edited to name contributors, supported servers and known issues.
11. Update `CITATION.cff` with the version and release date.
12. Close the release issue.

If a release is broken, do not delete or move the tag. Yank it on PyPI and publish a new patch version.

## Publishing

- The [release workflow](../.github/workflows/release.yml) runs on `v*` tags and does nothing until `pyproject.toml` exists.
- PyPI trusted publishing: before the first release, register a trusted publisher on PyPI for owner `Lourdhu02`, repository `llm-quantization-quality`, workflow `release.yml` and environment `pypi`. No PyPI token is stored in GitHub.
- The `pypi` environment in GitHub should require the maintainer's approval and allow only `v*` tags.
- Every built file gets a build provenance attestation from `actions/attest-build-provenance`.
- The PyPI project name is not reserved yet. The proposed name is `quantkld`, free on 18 December 2026 ([ADR 0010](adr/0010-package-name-quantkld.md)). Register it with the first release candidate.

## Support window

- Before `1.0.0`, only the latest minor release gets fixes.
- After `1.0.0`, the latest minor release gets bug fixes, and the previous minor gets security fixes for 3 months after a new minor release.
- Older lines get fixes only when release notes name a support end date and the maintainer has capacity. No version is LTS by default.
- The tool supports the Python versions in CI. Dropping a Python version is noted in the changelog and happens in a minor release.
- Readers of a fingerprint format major version stay in the tool for at least one minor release after a new major version is introduced, with a deprecation warning.

Security fixes are handled privately first, then released with an advisory as described in [SECURITY.md](../SECURITY.md).

## Archiving

Before archiving, publish a final status notice, known risks, the last valid fingerprint and prompt-set versions, and a path for forks. See [GOVERNANCE.md](../GOVERNANCE.md).
