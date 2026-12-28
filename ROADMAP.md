# Roadmap

Maintain one capability across direct Python, HTTP and MCP with executable
evidence from installed packages. Continue reference application and
interoperability work. Evaluate new hosts, persistence and protocol
projections through their contracts, lifecycle ownership and feasibility
tests.

The [backlog](BACKLOG.md) owns pending work. The
[`docs/MATURITY.md`](docs/MATURITY.md) matrix owns current support and evidence.

## Next release review

[1.0.4](https://github.com/Blandskron/agnara/releases/tag/v1.0.4) was published
on 10 November 2026. The [release status](docs/releases/release-status.json)
still describes that release. No new target has been selected. The recorded
publication pause through approximately March 2027 needs a maintainer decision
before scheduling another release. Preparation can proceed on `develop`.

### Scope since 1.0.4

**Prepare a minor 1.x release for review.** The
[public API manifest](docs/public-api.json) adds 19 provisional event exports
and removes no exported name relative to the tag. The HTTP adapter adds
`Http.websocket`. Before selecting a version, review stable signatures,
accepted inputs, errors and emitted schemas against the
[1.x compatibility contract](docs/PUBLIC_API.md#1x-compatibility-contract).
An export count alone cannot establish compatibility.

| Area | Candidate checks |
| --- | --- |
| [Inbound events](docs/EVENTS_INBOUND.md) | Verify CloudEvents decoding, settlement and AsyncAPI output from installed wheels. Keep exports provisional and broker ownership with the host. |
| [HTTP streaming](docs/HTTP_COMPOSITION.md#websocket-example) | Exercise origin rejection, first pull, frame limits and disconnect cleanup. Keep WebSocket support experimental. |
| [A2A](docs/A2A_SERVICE.md) and [CLI](docs/CLI_SPEC.md) | Recheck nesting limits, malformed inputs, target resolution and overwrite protection. |
| [Dependencies](docs/DEPENDENCIES.md) | Check OpenTelemetry API constraints in the shipped packages separately from the Django development fixture. Recheck advisories on the release commit. |
| [Python matrix](PERFORMANCE.md#python-315-support-review) | Confirm the support wording matches all seven wheel classifiers and the reviewed branch before publishing. Preserve the 3.14 minimum. |

### Release sequence

1. Reconcile the [unreleased changes](CHANGELOG.md#unreleased) with the
   [diff since the tag](https://github.com/Blandskron/agnara/compare/v1.0.4...develop).
   Check API compatibility and select one synchronized version. Confirm the
   release window with the maintainer.
2. Follow the [maintainer guide](docs/releases/README.md#prepare-and-review).
   Update the seven manifests, exact core pins, lockfile, release record,
   public API snapshot, manual and agent corpus together. Verify the published
   1.0.4 references remain accurate until the new artifacts are available.
3. Validate the candidate on Linux, Windows and macOS. Review the [quality
   gates](QUALITY_GATES.md), clean installs, browser tests, benchmark budgets,
   dependency audit and package provenance on the accepted commit. Attach
   evidence to the release issue and review any omissions.
4. Require a protected PR to `main` and a separate maintainer dispatch.
   Reconcile the release back to `develop` after verifying the published
   artifacts. Branch synchronization alone never selects a version.

## Python 3.15 readiness

[Validation evidence](docs/research/python-315-validation.md) · [Runtime comparisons](PERFORMANCE.md#runtime-benchmark-matrix)

Agnara requires **Python >=3.14**. Python 3.15 validation is research until
P315-12 passes and the maintainer approves the support declaration.

Open further work packages as their prerequisites are met. Runtime,
dependency, packaging and public API changes need their own scoped issue
and review.

The intended Agnara 1.x position, **only after the support gate passes**, is a Python >=3.14 baseline
with conventional CPython 3.14 and 3.15 validated; 3.15 free-threading has its
own evidence and maturity decision. Raising the minimum requires a later ADR
and supporting evidence. Initial compatibility with 3.14 is mandatory.

## Validation evidence

The [original investigation plan](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/ROADMAP.md#work-packages-and-dependency-order)
retains prerequisites, upstream references and the full acceptance criteria.
Use the linked results when reviewing a new candidate.

### P315-02 — CPython 3.15 free-threaded

Check [disabled-GIL evidence](docs/research/python-315-validation.md#free-threaded)
and the [P315-03 ownership audit](docs/research/python-315-validation.md#concurrency)
separately. Windows ecosystem coverage remains partial.

### P315-04 — Conventional benchmark baseline

Compare matching workloads against the [3.14 baseline](PERFORMANCE.md#python-315-results).
Record missing coverage and keep budgets independent of exploratory results.

### P315-05 — Free-threaded benchmark

Review the [paired core measurements](PERFORMANCE.md#free-threaded-core-results)
with GIL state and platform limitations. Keep the following investigations
separate from interpreter support and production changes.

- P315-06 and P315-07 cover [JIT](PERFORMANCE.md#cpython-315-jit-experiment)
  and [stream profiling](PERFORMANCE.md#stream-opening-and-tachyon-profiles).
- P315-08 through P315-10 cover [lazy imports](PERFORMANCE.md#cpython-315-lazy-imports),
  [frozen mappings](PERFORMANCE.md#cpython-315-frozendict-experiment)
  and [sentinels](PERFORMANCE.md#cpython-315-sentinel-experiment).

### P315-11 — Dependency compatibility matrix

Review the [dependency matrix](docs/research/python-315-validation.md#dependencies)
together with [P315-01 conventional validation](docs/research/python-315-validation.md#compatibility).
Distinguish wheel installs from source builds and report blocked dependencies.

### P315-12 — Support declaration

[Conventional compatibility review and evidence](PERFORMANCE.md#python-315-support-review)

Conventional support requires commit-linked evidence on **Linux, Windows and
macOS** for the full suite, architecture gates, packaging, wheel installs,
clean-room imports, public API, dependency compatibility, benchmark sanity and
updated documentation. Preserve conventional 3.14 validation on that same
candidate. Review skips/failures explicitly; no required missing evidence may
be converted into support by changing prose. Require final 3.15 build evidence
and maintainer review of the declaration.

Only then may the project say “Requires Python >=3.14; tested on CPython 3.14
and CPython 3.15,” with the precise matrix and limitations linked.

Free-threaded maturity is decided separately, per core/ecosystem and platform:

- **RESEARCH:** current state; design intent without completed validation.
- **EXPERIMENTAL:** audited scope with repeatable disabled-GIL evidence and
  explicit limitations; no broad compatibility commitment.
- **SUPPORTED:** maintained lanes, closed audit findings, dependency and
  platform evidence, regression coverage and an explicit maintainer-approved
  support policy for the claimed scope.

These are future declaration criteria, not a change to MATURITY's present
vocabulary or status. Conventional success cannot promote free-threading.
Optional research rejection does not prevent conventional support.

## Upstream reference checkpoint

Recheck interpreter, ABI and platform availability before each comparison.
The [original source list](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/ROADMAP.md#upstream-reference-checkpoint)
records the prerelease context. Use the final builds in the
[validation matrix](PERFORMANCE.md#python-315-support-review) for release review.
