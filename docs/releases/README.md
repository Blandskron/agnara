# Releases

The latest published release is **1.1.0**, which is also the baseline of the
agent discovery corpus. The Spanish [reference manual](../../index.html) still
covers 1.0.4.

| Release | Published | Notes | Evidence |
| --- | --- | --- | --- |
| 1.1.0 | 2026-12-29 | [Notes](v1.1.0.md) | [Status record](release-status.json) and [record below](#110-publication-record) |
| 1.0.4 | 2026-11-10 | [Notes](v1.0.4.md) | [Final run](https://github.com/Blandskron/agnara/actions/runs/42846856198) and [record at 1.1.0](https://github.com/Blandskron/agnara/blob/v1.1.0/docs/releases/RELEASE_CHECKLIST.md) |
| 1.0.3 | 2026-09-25 | [Notes](v1.0.3.md) | [Historical record](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/docs/releases/RELEASE_CHECKLIST.md#historical-103-release-record) |

All seven distributions share one version under
[ADR 0095](../adr/0095-synchronized-releases-and-curated-changelog.md). The
[roadmap](../../ROADMAP.md) decides what a release contains, the
[quality gates](../../QUALITY_GATES.md) decide whether it is ready, and
[publication.json](publication.json) records the Trusted Publishers. No new
target is selected yet, so the readiness tool reports the published release:

```bash
uv run python scripts/check_release_readiness.py
```

## Prepare and review

1. Select one target version and create an Issue. Work from reviewed
   `develop` on a release branch. Record the target in
   [release-status.json](release-status.json) and reconcile the publication
   target, candidate commit and verification state in
   [publication.json](publication.json). Preserve the prior publication
   evidence.
2. Use `scripts/set_workspace_version.py release <version>` to align all seven
   distributions, exact `agnara` pins and the lockfile. Check the resulting
   metadata and package descriptions.
3. Move the target changes from `[Unreleased]` to a dated changelog entry and
   write `docs/releases/v<version>.md`.
4. Run the full CI, public API, documentation, package build, installed-artifact,
   security and supply-chain gates. Review the exact source commit.
5. Rehearse compatibility against the previous release as described
   [below](#compatibility-rehearsal).
6. Merge the approved release PR to `main` through repository protections.
   Do not create a tag manually.

## Publish the accepted commit

Dispatch `release.yml` from the unchanged `main` commit with the same
`version` input in three separate phases. Each waits for the protected
`pypi` environment approval and verifies the prior phase's immutable
artifact set before continuing:

1. `bootstrap-1`: `agnara-a2a`, `agnara-cli`, `agnara-events`.
2. `bootstrap-2`: `agnara-http`, `agnara-mcp`, `agnara-telemetry`.
3. `final`: `agnara`, verification of all seven PyPI projects, immutable tag
   and GitHub Release, then reference-container publication.

Build and validate all fourteen artifacts from the same accepted commit.
Inspect package metadata and index readback. A failed phase requires
investigation; never overwrite a published version or bypass a protected gate.

## Reconcile

Record the published evidence in the Issue and in the two JSON records.
Propagate release-only changes back to `develop` by PR, move the agent
discovery baseline to the new version, then select the next development target
through the version tool. An urgent fix follows the same review, validation,
protected publication and propagation controls. `main` receives no ordinary
feature work.

## Compatibility rehearsal

Run this before proposing a version. It publishes nothing.

Export the previous tag and the candidate with `git archive` into separate
temporary directories. In the candidate copy only, set the release status
target and run `python scripts/set_workspace_version.py release <version>`,
then repeat it with `--check`. In each copy run
`uv build --all-packages --out-dir dist` and
`python scripts/check_distributions.py --workspace . --dist dist`. Export the
locked runtime requirements with
`uv export --locked --all-packages --no-dev --no-emit-workspace`, and install
each local wheel set with them into its own clean environment.

Import every manifest entry from the installed wheels and compare stability,
callable signatures, public methods and property getters. Run the previous
release's protocol suites against the candidate wheels, with test tooling after
the wheel environment on the import path and package origins verified. Set
`AGNARA_RUN_BROWSER_TESTS=1` for the separate browser run.

## 1.1.0 publication record

The protected workflow published 1.1.0 on 2026-12-29 from
[ac846f3](https://github.com/Blandskron/agnara/commit/ac846f3351a4b9594e3d1d51ccf5c62a52412997)
in [bootstrap-1](https://github.com/Blandskron/agnara/actions/runs/52600133900),
[bootstrap-2](https://github.com/Blandskron/agnara/actions/runs/52602018008) and
[final](https://github.com/Blandskron/agnara/actions/runs/52603975224). The
final run verified all seven distributions on PyPI and created the
[v1.1.0 release](https://github.com/Blandskron/agnara/releases/tag/v1.1.0) and
the reference container images. The changelog date, 2026-12-28, is the date the
candidate was cut.

The [rehearsal](https://github.com/Blandskron/agnara/blob/v1.1.0/docs/releases/RELEASE_CHECKLIST.md#110-compatibility-rehearsal)
compared 1.0.4 with the candidate source and found the 174 existing public
paths unchanged and 19 provisional Events names added. After publication, all
25 programs in [examples](../../examples/README.md) ran successfully against
the seven packages installed from PyPI, on Windows x64 with CPython 3.14.4.
Neither check certifies another platform.
