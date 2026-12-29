# Agnara release review

## Published baseline 1.0.4

The protected workflow published 1.0.4 on 2026-11-10 from
`b6fa9f1a9df9f8f2940d7bc351a4d40295887686`. The
[final phase](https://github.com/Blandskron/agnara/actions/runs/42846856198)
verified all seven distributions on PyPI and created the
[v1.0.4 release](https://github.com/Blandskron/agnara/releases/tag/v1.0.4).
The [status record](release-status.json) links all three runs.

## 1.1.0 compatibility rehearsal

**Recommend a minor release, subject to final gates.** Review [#899](https://github.com/Blandskron/agnara/issues/899)
compared [v1.0.4](https://github.com/Blandskron/agnara/releases/tag/v1.0.4)
with [de7da12](https://github.com/Blandskron/agnara/commit/de7da12a79767759dba72bcf5a3e136ba637c926)
on Windows x64, CPython 3.14.4. The 1.1.0 version was applied only to an
isolated export. These observations do not certify a future release commit.

| Check | Observation |
| --- | --- |
| Distribution inventory | Both source trees built seven wheels and seven sdists each. Both passed `scripts/check_distributions.py`. The trial version check and `uv lock --check` passed with all six exact core pins updated. |
| Installation | Separate environments installed each seven-wheel set with its exported runtime dependencies. Both passed `uv pip check` for 52 distributions. The trial passed the fresh installed-artifact reference application test. |
| Public surface | All 166 stable and eight provisional import paths retained their classifications. The only new exports were 19 provisional Events names. The added HTTP method is experimental. |
| Signatures | No removed or changed entries among 878 baseline export and public member records. Of these, 104 lacked inspectable signatures (exception constructors and inherited string methods). Only presence and classification were compared for those entries. |
| Protocol regression | The 1.0.4 HTTP, MCP, A2A and conformance suites passed 1,287 tests against the trial wheels. The 32 deferred Chromium checks passed separately. The 1.0.4 HTTP example returned the same sorted OpenAPI JSON in both environments. |
| CLI | All 140 trial tests in `test_schema.py`, `test_inspect.py` and `test_doctor.py` passed. |

### Upgrade considerations

- MCP now requires OpenTelemetry API >=1.45.2,<2 and telemetry raises its
  lower bound to the same version. Resolve application pins before upgrading.
- CLI schema export rejects duplicate JSON keys and unpaired surrogates.
  Target evaluation that exits early fails even for exit code zero.
- Provisional A2A projections consistently enforce 47 input and 31 output
  nesting levels. Test deeply nested payloads before rollout. The sampled
  HTTP schema comparison does not cover every application schema.
- Keep Python 3.14 as the minimum. [Conventional 3.15 support](../../PERFORMANCE.md#python-315-support-review)
  does not extend to the experimental free-threaded build.

### Reproduce without publishing

Export both revisions with `git archive` into separate temporary directories.
Only in the trial copy, set the release status target to 1.1.0 and run
`python scripts/set_workspace_version.py release 1.1.0`, then repeat with
`--check`. Run `uv build --all-packages --out-dir dist` and
`python scripts/check_distributions.py --workspace . --dist dist` in each.
Export locked runtime requirements with `uv export --locked --all-packages
--no-dev --no-emit-workspace`. Install each local wheel set and its runtime
requirements into a separate clean environment.

Import each manifest entry from the installed wheels. Compare stability,
callable signatures, public methods and property getters with
`inspect.signature`, normalizing process addresses. For regression tests,
make test tooling available after the wheel environment on the import path,
verify package origins, and run the suites listed above. Set
`AGNARA_RUN_BROWSER_TESTS=1` for the separate browser run.

## Unpublished 1.1.0 candidate

[Issue #901](https://github.com/Blandskron/agnara/issues/901) tracks
`release/v1.1.0` from `f002a77`. The [candidate notes](v1.1.0.md)
and changelog describe the proposed artifacts. The changelog date records
preparation. Confirm the actual date and publication window before approval.

- [ ] Record final-commit CI, installed-wheel, browser and performance results.
- [ ] Review API stability, lifecycle, interoperability and documentation.
- [ ] Recheck security advisories, SBOM, provenance and registry authorization.
- [ ] Resolve every mandatory gate in `scripts/check_release_readiness.py`
  before an independent maintainer decision on publication.

Use the [maintainer guide](README.md#prepare-and-review). The published
manual and agent discovery baseline remain at 1.0.4 until index verification.

## Prior evidence

The [1.0.3 checklist and publication runs](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/docs/releases/RELEASE_CHECKLIST.md#historical-103-release-record)
retain the missing formal review on PR #514 and the three local performance
budget overruns. Required release CI passed without changing those budgets.
