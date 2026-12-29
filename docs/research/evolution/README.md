# Agnara 1.x engineering audit

29 December 2026 · [Issue 903](https://github.com/Blandskron/agnara/issues/903) ·
[develop f002a77](https://github.com/Blandskron/agnara/tree/f002a774f37e230e2d7df02056b5479755322006)

**Retain the kernel. Invest first in evidence that a rule written once still
holds when a new host or an agent calls the operation.** The highest-value
immediate fixes concern release-specific guidance and generated applications.
Another orchestration layer would leave both problems intact.

| Decision | Evidence |
| --- | --- |
| Keep the additive 1.1.0 candidate under maintainer review | [Release comparison](#release-and-decision-evidence) and [single roadmap](../../../ROADMAP.md) |
| Differentiate on semantics, including denial before effects | [New parity experiment](#one-rule-three-entry-points), [18 alternatives and complements](ecosystem.md) and [protocol revisions](standards.md) |
| Keep the two skills and test smaller reading packets | [Agent measurements](agents.md) cover nine prompts, five tools, selection controls and two generated layouts. The regenerated full corpus saves 2,502 tokens. |
| Investigate registration variance before changing code | [Seven benchmark replays](performance.md) and [measurement records](measurements.json) |
| Keep authentication, orchestration and persistent recovery with hosts | [Threat model](../../THREAT_MODEL.md) and [independent application trials](field.md) |

The [backlog](../../../BACKLOG.md) is the execution queue. This review is a
dated evidence record. Product behavior remains governed by [maturity](../../MATURITY.md),
[API policy](../../PUBLIC_API.md) and the named contracts below.

## One rule, three entry points

The existing [shared guide](../../../tests/reference_apps/http_mcp_guide.py)
checks happy and malformed inputs. The [lifecycle suite](../../../tests/conformance/test_transport_resource_lifecycle.py)
also checks concurrent ownership, cancellation and denials across four
surfaces. The new [experiment](../../../tests/research/test_policy_parity.py)
keeps the same capability, ASGI lifespan, in-process MCP client and plans
alive. It lists the tool once and then changes a single application rule
without refreshing the list. All 12 calls passed their assertions.

| Rule and input | Direct | HTTP | MCP | Business resource opens / handler entries / closes |
| --- | --- | --- | --- | --- |
| Available, valid | Success 7 | 200 | Result 7 | 3 / 3 / 3 |
| Available, wrong type | Invalid input | 400 | Invalid input | 0 / 0 / 0 |
| Unavailable, valid | Forbidden | 403 | Forbidden | 0 / 0 / 0 |
| Unavailable, wrong type | Forbidden | 403 | Forbidden | 0 / 0 / 0 |

Each request evaluated the rule once. Only the three successes acquired a
resource. No owned task survived shutdown. This demonstrates a mutable
business decision on one event loop. It does not test a remote identity
provider, actual token revocation, network transport or a competing stack.
A custom policy object uses explicit `CapabilityDefinition` registration.
The convenience decorator accepts declarative metadata. Passing a
`policies` keyword there fails type checking and execution.

## Inventory and architecture gaps

A scan of package manifests and source at the base revision found seven
distributions, 117 Python source files under their `src` directories and
231 test modules named `test_*.py`. Public root counts differ from totals
across all governed submodules. See the [executable inventory](../../MATURITY.md#distributions).

| Package · root names · Python files | Runtime dependencies beyond the exact core pin | Verified scope and ceiling |
| --- | --- | --- |
| agnara · 41 · 48 | None, this is the kernel | Implemented declarations, plans, DI, policy, invocation, streams, introspection and extension ports. No durable scheduler or cross-app authority. |
| agnara-http · 14 · 22 | None | Stable composition, ASGI, RFC 9457, SSE, OpenAPI and reviewed UIs. Experimental server-stream WebSocket. JSON discovery endpoint and third-party UI extension are internal. |
| agnara-mcp · 20 · 9 | mcp 2.2.0 and OpenTelemetry API from 1.45.2 below 2 | Implemented bounded SDK profile. Transport lifecycle, Tasks and resumable interactions exceed it. |
| agnara-cli · 4 · 24 | None | Generator and local diagnostics. Profiles select templates. There is no general capability invocation command. |
| agnara-telemetry · 2 · 3 | OpenTelemetry API from 1.45.2 below 2 | Implemented hook bridges. Host supplies providers, propagation, exporters and shutdown. |
| agnara-a2a · 8 · 6 | a2a-sdk with HTTP server extra 1.3.0 | Provisional one-skill JSON-RPC result. No push, tasks or general streaming. |
| agnara-events · 19 · 5 | None | Provisional inbound structured events and optional AsyncAPI. No publisher, broker implementation or durable processing guarantee. |

### Source review and consequences

| Boundary and primary evidence | Observation | Decision and falsifiable check |
| --- | --- | --- |
| [Declaration and compile](../../../packages/agnara/src/agnara/application.py), [registry](../../../packages/agnara/src/agnara/capability/registry.py) | Application compilation closes registration. Plans and exposures have separate owners. Compiled metadata can still reference user objects. | Replace complete versioned snapshots on reconfiguration. Check duplicates and consistency across readers. Avoid a live global registry. |
| [Plan](../../../packages/agnara/src/agnara/execution/plan.py), [schemas](../../SCHEMA_CONTRACTS.md) | The plan prepares signature, schemas, graph and policy order. Explicit output controls validation. Serialization also has adapter-specific constraints. | Compile once per composed surface. Compare strict round trips, unsupported shapes and output failure before publishing optional schema adapters. |
| [Resolver](../../../packages/agnara/src/agnara/core/di/resolver.py) | Provider parameter bindings are cached on first resolution. Singleton initialization holds one container lock during creation. Invocation and singleton stacks close separately. | Measure first versus warm resolution and two unrelated slow initializers. Change locking only if contention is isolated and cancellation, order and once-only cleanup remain correct. |
| [Preflight](../../../packages/agnara/src/agnara/execution/_preflight.py), [runtime](../../../packages/agnara/src/agnara/execution/runtime.py) | Required scopes and policy checks precede materialization and effects. An adapter may already have parsed a bounded envelope. Replay preparation evaluates policy again. | Test both a malformed wire message and a valid envelope with invalid business input. Only the latter reaches the policy contract. Never infer authority from discovery. |
| [Context](../../../packages/agnara/src/agnara/execution/context.py), [nested calls](../../adr/0093-nested-capability-invocation-contract.md) | Child context and identity are fresh. The caller owns cancellation. Cross-app delegation is unresolved. | Bound fan-out and time at the caller. Require independent child authorization. Keep conversation state and durable coordination external. |
| [Stream lifetime](../../DIRECT_STREAMING.md), [HTTP](../../HTTP_COMPOSITION.md) | First pull may acquire resources before handshake commitment. Backpressure and cooperative cancellation cannot preempt synchronous side effects. | Distinguish denial before acquisition from teardown after acquisition. Test slow readers, early close and terminal failure after partial output. |
| [Errors](../../../packages/agnara/src/agnara/execution/result.py), [telemetry](../../TELEMETRY.md) | Canonical outcomes let each projection retain native errors. Correlation IDs do not identify retries. Observer cost depends on provider configuration. | Preserve cancellation, redact internal errors and compare trace counts with committed effects. Bound metric labels, isolate exporter failures and never log raw arguments by default. |
| [Introspection](../../../packages/agnara/src/agnara/introspection/descriptors.py), [surface agreement](../../../tests/integration/test_surface_agreement.py) | The wire revision is 1. The original architecture example used revision 0 and a different object shape. | This change uses an actual filtered snapshot and tests it. Check viewer-specific exposure detail, private names and stale catalogue behavior independently. |
| [CLI](../../CLI_SPEC.md), [version-aware guidance](agents.md) | The spec mixed proposed commands with installed commands. The original manifest label suggested blanket stability. Generated test discovery misses app tests. | This change scopes guidance and links the schema example. Remaining [template](https://github.com/Blandskron/agnara/issues/904) and [lookup](https://github.com/Blandskron/agnara/issues/905) work has separate acceptance tests. |

## Target architecture

The application owns a capability and its explicit ports. Compile the registry,
plans, input/output and policy configuration at startup. Each adapter validates
its own exposure and produces a dispatch artifact plus neutral availability
records where supported. The composition root owns one lifecycle per loop.
Serve a filtered discovery snapshot, then verify the actor and policy at each
execution. Emit a safe result, preserve cancellation, close each scope and
report the outcome. Keep application-owned side effects behind the policy
boundary. Make protocol-specific features opt-in.

| Projection | Preserve locally | Refuse or delegate |
| --- | --- | --- |
| Python | Typed inputs, canonical result, explicit direct idempotency and pull-based streams | No ambient principal or implicit cross-application calls |
| HTTP / SSE | Status, headers, binding, problem details and stream commitment | Host verifies identity, TLS, CORS, ingress quotas and proxy trust |
| MCP | Tool name, filtered list, schemas, request correlation and protocol errors | Reauthorize at call. Host owns remote session, consent and model selection |
| A2A | Card, admitted message, principal resolution and deadline | Tasks, push and stream require separate profile review |
| Events | Structured envelope, bounded attempts, outcome and settlement mapping | Broker ACLs, retries, dead letters and effect reconciliation are external |
| WebSocket | Exact origin, handshake-bound inputs, first pull and frame budget | Bidirectional command traffic needs a separate design |
| CLI and asynchronous workers | Proposed hosts can call the public direct boundary with explicit context | No shipped generic job runtime. Keep leases, replay, scheduling and history in a worker system |

For a new transport require a versioned wire fixture, a direct-call oracle,
a denial and cleanup matrix and a rollback that removes only the binding.
A semantic addition to core needs evidence from independent transports,
a compatibility review and an accepted ADR. Prefer the [embedding contract](../../adr/0094-framework-neutral-embedding-contract.md)
when a service already owns authentication and transactions.

## Release and decision evidence

Compared [v1.0.4](https://github.com/Blandskron/agnara/releases/tag/v1.0.4),
the base revision and [main 7c948a6](https://github.com/Blandskron/agnara/commit/7c948a6fa80c044c59eb499beca6801ca7e55640)
using Git blobs. The first diff touched 309 files. The release preparation
diff from the base touched 32. For each `docs/public-api.json` map
`(module, export name)` to stability. Both new snapshots retained all 174
old paths with identical status and added 19 provisional Events paths.
The [signature rehearsal](../../releases/RELEASE_CHECKLIST.md#110-compatibility-rehearsal)
covers 878 records, 104 without inspectable signatures. This limits the
compatibility conclusion. [Main CI](https://github.com/Blandskron/agnara/actions/runs/52525412827)
passed. The GitHub release list and all seven PyPI JSON project responses
still showed 1.0.4 at the audit cutoff.

Read the [ADR index](../../adr/README.md) and [RFC index](../../rfc/README.md)
with the pinned Git blobs they reference. Counting local numbered records
and unique linked filenames yielded 7 local and 92 archived ADRs, 18 marked
accepted and 81 proposed. There were 3 local and 10 archived RFCs.
Status is a historical declaration. Current implementation and subsequent
decisions must be checked independently. Do not infer missing records from
numbering gaps.

| Inputs reconciled | Disposition |
| --- | --- |
| RFCs 0001–0004, 0006–0008 | Follow executable contracts for runtime, scaffolding, documentation, DI, exposure, distribution and embedding. Retain the original questions in Git. |
| RFC 0005 | Delegation remains draft. Require an authority model and independent approval before adding policy semantics. |
| RFCs 0009–0011 and 0013 | Preserve the accepted stream, inbound event and WebSocket boundaries. A2A and Events remain provisional. Wider projections need their own evidence. |
| RFC 0012 and ADR 0102 | Durable recovery remains application-owned. The [worker probe](../../../experiments/durable/probe.py) is feasibility evidence. |
| [A2A](../../../experiments/a2a/probe.py), [events](../../../experiments/events/evt03_probe.py), [WebSocket](../../../experiments/websocket/loopback.py), [Pydantic](../../../experiments/pydantic_schema_adapter.py) and [msgspec](../../../experiments/msgspec_schema_adapter.py) | Keep scoped fixtures and observed results. Promote only after equivalent schemas, lifecycle, version and host checks. Historical broker and network experiments were not all repeated. |
| [Python evidence](../python-315-validation.md), [budgets](../../../PERFORMANCE.md) and frozen prompt protocol | Retain evidence in place. The roadmap owns future criteria and the backlog retains reference apps, protocol feasibility and Windows 3.15t work. |

## Security, reproducibility and limits

On Windows x64 with conventional CPython 3.14.4 the locked workspace checked
all seven editable distributions. The existing suite passed 5,013 tests
with 38 skips. The separate Chromium lane passed its 32 tests. Two symlink
cases and four release parameter cases were skipped. The
[agent study](agents.md) separates a published-wheel run from the checkout.
Local execution does not certify another platform.

The [runtime audit](../../../SECURITY.md#repository-controls-and-alert-triage)
used the documented locked export and pip-audit 2.10.1 in strict mode.
The documented uvx invocation returned 49 third-party rows. Repeating with
`uvx --python 3.14 --from pip-audit==2.10.1 pip-audit` and the same arguments
returned 45. Neither reported known advisories on 29 December. Only the
second set matched every third-party name and version in a clean Windows
3.14.4 install. The extra rows were aiologic, culsans, sniffio and wrapt.
The installed A2A SDK conditions culsans on Python below 3.13. The first
auditor interpreter was not recorded. Check the interpreter and selected
graph explicitly under [#907](https://github.com/Blandskron/agnara/issues/907).
This local result cannot establish a CI mismatch. It excludes development
tooling, other platforms, private alerts and later advisories. Repeat on the release
commit. Review build identity, SHA-pinned actions, per-file digests, independent
CycloneDX verification, PEP 740 attestations and protected approval as separate
checks. No publication workflow or private alert disposition was performed.

### Local rebuild experiment

Two independent output directories on the same Windows host produced seven
wheels and seven source distributions each. All 14 corresponding SHA-256
digests matched. Both inventories passed the independent SBOM checker and
both SBOMs had digest
`2ab9dda9bfb7d96de3999dc7fea3e5c29bac9cc00e65ceaeb0c05912a89ec527`.
The inventory contained seven first-party components and 46 dependencies.
The Emscripten-only httpx2-jsfetch entry accounted for the difference from
the Windows installation. Installing the runtime requirements then all local
wheels with index access disabled for the latter passed `uv pip check` for
52 distributions and `scripts/check_distributions.py --require-installed`
for all seven first-party packages under isolated Python.

Use the audited development sources with uv 0.12.8 and set
`SOURCE_DATE_EPOCH=1798488382` from the base commit. Run the following
twice with distinct output paths, then compare by filename and digest.
This controls timestamps on one machine. It provides no independent-builder,
published-wheel or candidate 1.1.0 provenance guarantee.

```bash
uv lock --check
uv build --all-packages --out-dir .venv/repro-a
uv run --locked python scripts/check_distributions.py --workspace . --dist .venv/repro-a --expected-version 1.0.4
uv run --locked python scripts/generate_sbom.py --workspace . --dist .venv/repro-a --version 1.0.4 --output .venv/repro-a.cdx.json
uv run --locked python scripts/check_sbom.py --workspace . --dist .venv/repro-a --version 1.0.4 --sbom .venv/repro-a.cdx.json
```

### Reproduction

Reproduce in a fresh checkout with the locked environment. Run the
[quality gates](../../../QUALITY_GATES.md) plus the following focused checks.

```bash
uv run --locked pytest tests/research tests/conformance tests/security tests/property
uv run --locked python scripts/render_agent_docs.py --check
uv run --locked python scripts/check_public_imports.py examples scripts/research
uv run --locked python scripts/check_distributions.py --workspace .
```

Review the raw measurements and the host assumptions before using any
number for a release or procurement decision.
