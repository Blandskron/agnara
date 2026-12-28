# Roadmap

Maintain one capability across direct Python, HTTP and MCP with executable
evidence from installed packages. Continue reference application and
interoperability work. Evaluate new hosts, persistence and protocol
projections through their contracts, lifecycle ownership and feasibility
tests.

The [backlog](BACKLOG.md) owns pending work. The
[`docs/MATURITY.md`](docs/MATURITY.md) matrix owns current support and evidence.

Per maintainer direction on 2026-09-28, package publication remains paused
until approximately March 2027. Work continues on `develop` under
`[Unreleased]`. Publication requires a separate maintainer decision and the
[release gates](docs/MAINTAINERS_RELEASE.md).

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

## Work packages and dependency order

Priorities express research order, not GitHub label requirements.
P315-11 can collect dependency evidence
alongside P0 work; its closure is required for ecosystem conclusions, not for
starting isolated core validation. Conventional support does not wait for
optional JIT, lazy-import, frozendict or sentinel adoption.

| ID | Priority | Work | Additional prerequisites for closure |
| --- | --- | --- | --- |
| P315-01 | P0 | Conventional compatibility | P315-11 conventional dependency evidence |
| P315-02 | P0 | Independent 3.15t validation: core, then ecosystem | P315-03; P315-11 for ecosystem |
| P315-03 | P0 | Free-threading concurrency audit | Audited ownership and reproducible race evidence |
| P315-04 | P1 | Conventional 3.14 vs 3.15 baseline | P315-01 correctness for measured paths |
| P315-05 | P1 | Conventional 3.15 vs 3.15t measurements | P315-02 and P315-03 for measured scope |
| P315-06 | P2 | JIT experiment | P315-04; P315-05 if a combined build is eligible |
| P315-07 | P1 | Profiling / Tachyon | P315-01 correctness for profiled paths |
| P315-08 | P2 | Lazy imports research | P315-01 and P315-07 |
| P315-09 | P2 | frozendict research | P315-03 and P315-07 |
| P315-10 | P2 | Sentinel research | P315-01; 3.14 compatibility review |
| P315-11 | P1 | Dependency compatibility matrix | Exact resolved/build evidence per cell |
| P315-12 | P3 | Official support declaration | P315-01, P315-04, P315-11 and final support gate |

### P315-01 — CPython 3.15 compatibility

[Recorded evidence](docs/research/python-315-validation.md#compatibility)

Run the complete suite and architecture gates on conventional CPython 3.15
while retaining the 3.14 reference lane. Cover kernel, HTTP, MCP, CLI,
telemetry, public API, dependency resolution, packaging and clean-room wheel
installation/import of the complete distribution set. Include browser and
integration lanes required by [QUALITY_GATES](QUALITY_GATES.md).

Deliver a commit-linked report with exact interpreter/dependency versions,
commands, OS, pass/fail/skip results and classified failures. Revalidate on a
final CPython 3.15 build before declaring support; prerelease success alone
does not close P315-12. No minimum-version increase follows from passing.

### P315-02 — CPython 3.15 free-threaded

[Recorded evidence](docs/research/python-315-validation.md#free-threaded)

Maintain an independent CPython 3.15t lane, separating:

- **Core:** stdlib-only kernel installation/import and focused kernel,
  architecture and concurrency evidence, with test tooling accounted for.
- **Ecosystem/adapters:** HTTP, MCP, CLI, telemetry and optional host/schema
  fixtures, each with its own dependency and platform results.

Record build identity, free-threading configuration and actual GIL state
before and after dependency imports and during the workload. An extension
that re-enables the GIL invalidates that cell as free-threaded evidence; record
it as blocked with the dependency identified. Never silently force the GIL on
to turn a failure green. Installation alone is not concurrency validation.

Acceptance requires P315-03 evidence, failure attribution and repeatable
correctness/cancellation/cleanup runs on each claimed platform. A passing
isolated core cell cannot promote the whole ecosystem. No free-threaded
compatibility claim precedes the audit.

### P315-03 — Free-threading concurrency audit

[Recorded evidence](docs/research/python-315-validation.md#concurrency)

Inventory every stateful object with owner, lifetime, mutation sites,
publication/freeze point, thread/event-loop access contract, synchronization
and a reproducer or justified confinement rule. Include any other state
shared between threads. Search for
data races, check-then-act races, mutation after freeze (including mutable
values behind read-only mappings), accidental GIL-dependent caches, concurrent
iteration, missing locks and unnecessary locks. An asyncio lock does not by
itself establish a cross-thread contract. Respect existing event-loop/lifecycle
ownership; this program does not silently promise cross-loop runtime reuse.

Acceptance: reviewed inventory plus deterministic barrier-controlled race
tests and bounded stress evidence under an actually disabled GIL. Include
failure, cancellation and cleanup; assign every finding a disposition and
regression test before claiming the affected boundary is compatible. Any
policy-order or lifecycle change requires the existing ADR/review discipline.

### P315-04 — Conventional benchmark baseline

[Recorded evidence](PERFORMANCE.md#python-315-results)

Compare conventional CPython 3.14 and 3.15 using the
[runtime benchmark matrix](PERFORMANCE.md#runtime-benchmark-matrix). Cover startup, compilation, invocation, dependency
resolution, policies, schema validation, HTTP, MCP, telemetry, idempotency,
nested composition, streaming and memory. Record missing workload coverage as
a future task; never silently substitute a different workload for one runtime.
Acceptance is a reproducible report with raw evidence and benchmark sanity,
not a required speedup. Preserve all current performance budgets.

### P315-05 — Free-threaded benchmark

Compare conventional 3.15 with 3.15t separately from the version comparison.
Measure CPU-bound concurrency, concurrent capabilities, shared registries,
DI, async plus threads, HTTP and MCP, including synchronization and memory
costs. Keep thread counts, event-loop ownership, workload and external services
equivalent. **Free-threaded Python is not assumed faster than conventional
CPython; it will be measured.** Acceptance requires validated correctness for
the measured scope, disabled-GIL evidence and retained raw samples.

### P315-06 — JIT experiment

See the [Windows JIT measurements and recommendation](PERFORMANCE.md#cpython-315-jit-experiment).

Classification: **EXPERIMENT**; never an Agnara requirement. Compare conventional
3.15 with 3.15 + JIT through the existing benchmark workloads. Check upstream
build/platform eligibility before adding any combination. Compare 3.15t with
3.15t + JIT only if CPython actually supports that combination at execution
time; otherwise record it as ineligible, not as a missing Agnara feature.

Separate cold start from warmed steady state and record JIT availability and
enabled state outside timed samples. Deliver reproducible observations and a
retain/reject recommendation; an optimization requires evidence and a separate
reviewed change. JIT findings cannot gate ordinary 3.15 compatibility.

### P315-07 — Profiling / Tachyon

Plan a profiling pass using the applicable 3.15 profiling facilities,
including Tachyon where supported. Inspect CapabilityRuntime, direct invocation,
DI, policy evaluation, schema validation, request binding, serialization, HTTP
and MCP projection, telemetry, idempotency and nested composition.

Retain profiler/build versions, platform/permissions, commands, sampling
configuration, raw profiles and workload identities. Measure profiling
overhead separately; do not use instrumented samples as unprofiled benchmark
results. Acceptance is reproducible hotspot evidence linked to optimization
hypotheses, before any optimization is selected.

### P315-08 — Lazy imports research

See the [lazy import measurements and decision](PERFORMANCE.md#cpython-315-lazy-imports).

Study PEP 810 first in agnara-cli, agnara-http, agnara-mcp and
agnara-telemetry; no automatic kernel adoption. Compare 3.15 eager and lazy
imports for CLI cold start, import time, application/container startup, memory
and dependency loading. Include deferred errors, import side effects, cycles,
concurrent first use and deterministic registration/compilation behavior.

Acceptance is measured benefit/cost plus a semantics and 3.14 compatibility
decision. A future experiment must not introduce 3.15-only syntax into shipped
3.14-compatible modules. Adoption needs its own reviewed decision and tests.

### P315-09 — frozendict research

See [frozendict measurements and compatibility findings](PERFORMANCE.md#cpython-315-frozendict-experiment).

Compare MappingProxyType with 3.15 frozendict for construction, lookup, memory,
equality, hashing where applicable, serialization, copying, free-threading,
ergonomics and compatibility. Registry, plan, policy and adapter mappings are
candidate inspection sites, not approved migrations. Examine live-view versus
snapshot semantics, nested mutable values and unhashable contents explicitly.

Acceptance is an isolated experiment report and a semantics/compatibility
recommendation. **No frozendict migration while Python 3.14 remains the
baseline.** Any later migration requires a separate architecture decision.

### P315-10 — Sentinel research

See the [sentinel behavior and compatibility results](PERFORMANCE.md#cpython-315-sentinel-experiment).

Inspect the existing object sentinel in
`packages/agnara/src/agnara/core/di/resolver.py` and `_MISSING = object()` in
`packages/agnara-cli/src/agnara_cli/_target.py`. Compare the standard 3.15
sentinel's identity semantics, typing, serialization, representation, debugging,
internal API impact and Python 3.14 compatibility.

Acceptance is a behavior/compatibility report and a retain/reject/defer
recommendation. Any migration requires separate approval and must preserve the baseline.

### P315-11 — Dependency compatibility matrix

[Recorded evidence](docs/research/python-315-validation.md#dependencies)

Use current manifests and `uv.lock` as the initial inventory, then record the
exact versions actually resolved. Do not equate an upstream classifier or an
available wheel with passing Agnara integration tests.

| Layer | Required inventory |
| --- | --- |
| Core | `agnara` stdlib-only runtime; keep third-party test tooling separate |
| MCP | Pinned MCP SDK and its transitive dependencies |
| Telemetry | OpenTelemetry API; SDK/exporters as application-owned fixtures |
| Schema fixtures | Pydantic and its native dependencies; msgspec |
| ASGI / hosts | Starlette, FastAPI, Litestar, Django; Uvicorn/Granian only where actually selected for a workload |
| Persistence fixture | SQLAlchemy and the selected driver/backend |
| Testing | pytest, Hypothesis, Playwright and transitive tooling |
| Packaging / tooling | uv, pip, hatchling, wheel/build tooling, Ruff and ty as applicable |

For **each dependency and OS**, record separate conventional 3.15 and 3.15t
cells: exact version, interpreter/ABI, wheel versus source build, resolution,
install/import, integration result, GIL behavior, upstream issue, owner and
evidence link. Start every cell as **NOT RUN**. Distinguish Agnara failures,
dependency failures, unsupported builds and tooling blockers. A third-party
failure is not automatically a core defect. Acceptance requires all claimed
ecosystem cells to pass or explicit exclusions that narrow the claim.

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

Reviewed on 2026-09-21 against Python's 3.15 prerelease documentation. Recheck
these sources before each experiment; upstream capability is not Agnara support.

- [PEP 790 release schedule](https://peps.python.org/pep-0790/) schedules the
  final release for October 2026; it does not unlock this program.
- [Python 3.15 changes](https://docs.python.org/3.15/whatsnew/3.15.html)
  describe lazy imports (PEP 810), frozendict (PEP 814), sentinel (PEP 661)
  and profiling/Tachyon (PEP 799). They are research inputs here.
- [Free-threading guide](https://docs.python.org/3.15/howto/free-threading-python.html)
  explains build detection, actual GIL state and extension compatibility.
- [CPython build options](https://docs.python.org/3.15/using/configure.html)
  describe free-threading and experimental JIT configuration; verify the
  selected platform and combination before an experiment.
