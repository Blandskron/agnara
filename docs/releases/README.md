# Releases

The latest published release and current agent discovery baseline are 1.0.4.

- [1.1.0 candidate notes](v1.1.0.md) (unpublished)
- [1.1.0 compatibility rehearsal](RELEASE_CHECKLIST.md#110-compatibility-rehearsal)
- [1.0.4 release record](RELEASE_CHECKLIST.md#published-baseline-104)
- [1.0.4 notes](v1.0.4.md)
- [1.0.3 notes](v1.0.3.md)
- [Candidate status and prior publication evidence](release-status.json)
- [Trusted Publisher configuration](publication.json)

The readiness tool now evaluates 1.1.0. Prior evidence applies only to 1.0.4. Check the [roadmap](../../ROADMAP.md) and [quality gates](../../QUALITY_GATES.md)
before selecting a version. Follow [ADR 0095](../adr/0095-synchronized-releases-and-curated-changelog.md)
for all seven packages.

## Prepare and review

1. Select one target version and create an Issue. Work from reviewed
   `develop` on a release branch. Record the target in
   `docs/releases/release-status.json`. Reconcile the publication target,
   candidate commit and verification state in [publication.json](publication.json)
   through the release process. Preserve the prior publication evidence.
2. Use `scripts/set_workspace_version.py release <version>` to align all seven
   distributions, exact `agnara` pins and the lockfile. Check the resulting
   metadata and package descriptions.
3. Move the target changes from `[Unreleased]` to a dated changelog entry and
   write `docs/releases/v<version>.md`.
4. Run the full CI, public API, documentation, package build, installed-artifact,
   security and supply-chain gates. Review the exact source commit.
5. Merge the approved release PR to `main` through repository protections.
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

Record published evidence in the Issue. Propagate release-only changes back to
`develop` by PR, then select the next development target through the version
tool. An urgent fix follows the same review, validation, protected publication
and propagation controls. `main` receives no ordinary feature work.
