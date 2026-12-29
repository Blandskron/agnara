# Agnara 1.x roadmap

**Prove that changing a capability's policy once protects every supported
entry point.** Teams should be able to add another consumer without copying
business logic, relaxing authorization or losing ownership of resources.

This is the strategic plan. The [backlog](BACKLOG.md) orders executable work.
[Maturity](docs/MATURITY.md) and `docs/public-api.json` define today's
boundaries. The [audit](docs/research/evolution/README.md) records the
29 December 2026 evidence and open questions. Milestones are proposals for
review. They do not authorize publication or promote an experiment.

## Next release review

Retain **1.1.0 as the prepared minor candidate**. [PR 902](https://github.com/Blandskron/agnara/pull/902)
landed on [main](https://github.com/Blandskron/agnara/tree/7c948a6fa80c044c59eb499beca6801ca7e55640).
Its [release record](https://github.com/Blandskron/agnara/blob/7c948a6fa80c044c59eb499beca6801ca7e55640/docs/releases/release-status.json)
is in progress. At review time [1.0.4](https://github.com/Blandskron/agnara/releases/tag/v1.0.4)
remains the published set. The [local record](docs/releases/release-status.json)
tracks the unpublished 1.1.0 candidate. The publication pause through approximately March
2027 still needs a maintainer decision. There is no scheduled release here.

The [compatibility rehearsal](docs/releases/RELEASE_CHECKLIST.md#110-compatibility-rehearsal)
and independent manifest diff support a minor version. All 166 stable paths
remain. The new 19 Events exports are provisional, WebSocket is experimental
and conventional 3.15 joins 3.14. Recheck malformed input, CLI overwrite
refusal, API signatures, dependency pins and migration notes on the actual
candidate. A failed check returns the candidate to review.

After a verified publication, propagate the reviewed changes back by PR.
Reconcile this plan, release records, changelog and agent material explicitly.
Use patches for compatible corrections and minor versions for additive
contracts under the [1.x policy](docs/PUBLIC_API.md#1x-compatibility-contract).
Select numbers during release review under [ADR 0095](docs/adr/0095-synchronized-releases-and-curated-changelog.md).
A proposed break needs alternatives, an accepted decision, deprecation and
migration examples, consumer tests and maintainer approval. No major version
is assumed.

## Milestones and dependencies

Points estimate relative effort on the Fibonacci scale, including verification.
P0 blocks a claim or decision, P1 addresses measured friction or essential
evidence, and P2 explores a conditional need. Dependencies refer to evidence.
An unpublished release need not stop experiments on identified candidate wheels.

### Cycle 0 — Trust the baseline

| Initiative | Problem and evidence | Deliverable, acceptance and validation | Risk and fallback |
| --- | --- | --- | --- |
| REL-01 · P0 · 5 · reviewed main | [Preparation](https://github.com/Blandskron/agnara/issues/901) and publication differ. The same version can identify different bytes. | Commit-bound decision packet covering seven distributions, six exact pins, API diff, cross-platform gates, audit, provenance and pause decision. Require every mandatory check before each authorized phase and seven verified index readbacks before recording publication. | Stale evidence or mixed sets. Stop and review the affected phase with the maintainer. |
| REL-02 · P1 · 3 · locked export | [Local audit counts](docs/research/evolution/README.md#security-reproducibility-and-limits) differed by interpreter selection. | Capture the audit interpreter and compare normalized names and versions with an isolated install per target. Require zero unexplained differences and a conditional dependency regression test. | Incomplete platform coverage. Preserve strict checks and withhold the affected claim. |
| PORT-00 · P1 · 5 · candidate wheels | [KronMCP](docs/research/evolution/field.md#first-consumer-to-revalidate) already uses core but its version range excludes 1.1.0. | Compare released and trial core under the same separately owned MCP host. Record resolver results, zero unapproved effects and no orphaned calls during catalogue replacement. | Conflating SDK and core upgrades. Keep isolated pins and report migration cost separately. |
| AX-01 · P1 · 3 · tagged wheels | [Lookup](docs/research/evolution/agents.md#machine-interfaces-and-runtime-discovery) can suggest checkout-only APIs. | Versioned export inventory. Query all five tools against installed and checkout fixtures. Zero unavailable names advertised as usable and no implicit opt-in. | Stale snapshot. Keep the manual and installed verification path. |
| DX-01 · P1 · 3 · independent | [Generated projects](docs/research/evolution/agents.md#two-paths-to-running-code) skip five app tests and modular instructions omit DI. | Reproduce both layouts from wheels. Default collection equals the root plus app test union exactly. All documented commands pass after registration. Check dry-run, collision refusal and a failing test control. | Duplicate collection or overwritten projects. Limit fixes to new templates and document migration. |

**Exit** — explicit release disposition including hold if needed, a consumer
upgrade report, trustworthy version lookup and two reproducible starter projects. Publication remains a
separate maintainer action.

### Cycle 1 — Prove portability and cost

| Initiative | Problem and evidence | Deliverable, acceptance and validation | Risk and fallback |
| --- | --- | --- | --- |
| PORT-01 · P1 · 8 · AX-01 | [Sharing handlers](docs/research/evolution/ecosystem.md) alone cannot prove shared enforcement. | Run installed Python/HTTP/MCP and an equivalent alternative. Change one rule after discovery. Require zero denied effects, expected outcomes on every supported path, one business definition and zero outstanding resources. Report per-host edits and wire differences. | Unequal semantics. Publish exclusions and keep embedding optional. |
| SEC-01 · P1 · 5 · PORT-01 fixtures | [Authority boundaries](docs/THREAT_MODEL.md) depend on host identity, replay and shutdown. | Interleave two tenants, revoke permission, expire consent and cancel before and after entry. Require zero cross-tenant reads, forbidden writes, secret markers and leaked scopes. Record ambiguous effects for reconciliation. | Host behavior differs. Disable affected projection and repeat with explicit limits. |
| PERF-01 · P1 · 5 · independent | [Repeated measurements](docs/research/evolution/performance.md) show unstable local registration ratios. | Retain CI gates. Archive matching control and candidate records with tail, CPU, RSS and cold-start evidence. A seeded over-budget record must fail CI. Require repeatability on isolated workers before any new blocking threshold. | False precision. Keep noisy metrics observational. |
| AX-02 · P1 · 8 · AX-01 + DX-01 | [Section selection](docs/research/evolution/agents.md) reduces initial context. End-to-end value is unknown. | Preregister three clients, four arms and safety checks. Complete 180 implementation and 90 neutral pilot trials with costs and failures. Expand before adoption. Target at least 15% lower median total input and exclude a success loss above five percentage points with a one-sided 95% bound. Zero safety regressions. | Model drift or contamination. Keep full guides, stratify and rerun affected cells. |

**Exit** — publish comparable results with controls, uncertainty and exclusions.
A neutral or negative result closes an experiment without creating a feature
commitment.

### Cycle 2 — Validate independent hosts

| Initiative | Problem and evidence | Deliverable, acceptance and validation | Risk and fallback |
| --- | --- | --- | --- |
| FIELD-01 · P1 · 8 · PORT-01 + SEC-01 | [Application scenarios](docs/research/evolution/field.md) need independent replication. | Run a Kron and an unrelated host with the same contract. Require two reproducible installs, equivalent refusal and cleanup, zero mandatory Kron imports and one external developer migration report. | Private infrastructure unavailable. Record fixtures separately and retain experimental status. |
| EVT-01 · P2 · 8 · SEC-01 + PERF-01 | [Inbound settlement](docs/EVENTS_INBOUND.md) cannot guarantee durable effects. | Compare two broker environments. Interrupt before commit, after commit and before acknowledgement. Require bounded retries, one committed effect per scoped key and accounted outcomes after restart. | Duplicates or lost settlement. Quarantine ambiguous deliveries and retain application ownership under ADR 0102. |
| COMPAT-01 · P2 · 5 · PERF-01 | [SDK drift](docs/research/evolution/standards.md) and Windows 3.15t evidence differ by platform. | Separate pin trials and a disabled-GIL wheel inventory per platform. Require all supported lanes green and explicit missing-wheel records. Recheck free threading after extension imports. | Silent GIL fallback or protocol drift. Retain old pins and experimental labels. |

**Exit** — review each host independently. A stable promotion requires
repeatable install, conformance, upgrade, security, lifecycle and ownership
evidence plus an accepted decision.

### Cycle 3 — Admit only justified extensions

| Initiative | Problem and evidence | Deliverable, acceptance and validation | Risk and fallback |
| --- | --- | --- | --- |
| EXT-01 · P2 · 5 per study · FIELD-01 plus applicable EVT-01 or COMPAT-01 | [Open RFCs](docs/rfc/README.md) leave delegation, richer A2A, events and bidirectional streaming unresolved. CLI invocation and worker bindings also need real consumers. | One feasibility Issue per repeated need. Require two independent workloads, explicit failure semantics, a reversible adapter prototype and equivalent denial and teardown tests. Record adopt, defer or reject. | Core growth or expanded authority. Keep the host recipe unless a separate RFC and ADR justify shared semantics. |

**Exit** — a written decision for each evaluated proposal. The core continues
to exclude model calls, brokers, workflow history and protocol SDKs.

## Quality and ownership

Every cycle inherits [quality gates](QUALITY_GATES.md), [private reporting](SECURITY.md)
and [Profile A](GIT_WORKFLOW.md#pull-request-review-model). A contributor
supplies a minimal reproducer, expected outcome, public imports and rollback.
The maintainer reviews the final diff and owns promotion and merge. Check unit,
contract, property, integration, installed-wheel and protocol tests at the
changed boundary. Review skips independently. Tie manuals to release tags and
test results to commits and artifact digests. Track external reproductions,
time to first passing application, review latency and unresolved regressions.
Publish denominators and failures.

## Python 3.15 readiness

The [original investigation](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/ROADMAP.md#work-packages-and-dependency-order)
and the following gates inform COMPAT-01.

### P315-02 — CPython 3.15 free-threaded

Check [disabled-GIL evidence](docs/research/python-315-validation.md#free-threaded)
and [ownership](docs/research/python-315-validation.md#concurrency) separately.

### P315-04 — Conventional benchmark baseline

Repeat the [paired baseline](PERFORMANCE.md#python-315-results) on matching
builds. Keep exploratory results separate from budgets.

### P315-05 — Free-threaded benchmark

Check [core measurements](PERFORMANCE.md#free-threaded-core-results) with
GIL state, platform and worker count. Review [JIT, profiling, imports, mappings
and sentinel trials](PERFORMANCE.md#runtime-benchmark-matrix) independently.

### P315-11 — Dependency compatibility matrix

Record [wheel and source coverage](docs/research/python-315-validation.md#dependencies)
and blocked packages for each interpreter and platform.

### P315-12 — Support declaration

Conventional 3.14 and 3.15 are supported. Keep 3.14 as minimum until a separate
ADR. Require same-commit Linux, Windows and macOS evidence for the full suite,
architecture, packaging, clean wheel installs, public API, dependency checks,
benchmark sanity and documentation before extending support. Review skips
and obtain maintainer approval on a final interpreter release.

3.15t remains experimental. Assess core and ecosystem separately by platform.
Research becomes experimental with an audited scope and repeatable disabled-GIL
evidence. Support also requires maintained lanes, closed findings, dependency
coverage, regressions and an explicit maintainer decision.
