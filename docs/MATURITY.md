# Subsystem Maturity

This is the status record for the current code, which starts from the published
1.1.0 release. The [roadmap](../ROADMAP.md) plans what comes next. `tests/architecture/test_documentation_consistency.py`
checks the public surface counts against the installed packages.

## Vocabulary

| Status | Meaning |
| --- | --- |
| `IMPLEMENTED` | Works today, covered by tests, usable from the published or repository packages. |
| `EXPERIMENTAL` | Works, but the surface is expected to change and is not a compatibility commitment. |
| `DESIGNED` | A decision exists in an ADR or RFC; no runtime behaviour yet. |
| `PLANNED` | Agreed to be built, with no design decision recorded yet. |
| `RESEARCH` | Not agreed. Needs an RFC before it becomes `PLANNED`. |
| `DEFERRED` | Deliberately postponed, with the reason recorded. |
| `DEPRECATED` | Still present, scheduled for removal. |
| `REMOVED` | Gone; kept here only while references may survive. |

A subsystem with no entry is `RESEARCH` by default. Absence is not a promise.

## Distributions

| Package | Status | Published to PyPI | Public names | Notes |
| --- | --- | --- | --- | --- |
| `agnara` | `IMPLEMENTED` | yes | 41 | Standard-library kernel. [Plan tests](../tests/unit/execution/test_plan.py) and the subsystem table below define the implemented boundary; durable execution, delegation and cross-application composition remain absent. |
| `agnara-http` | `IMPLEMENTED` | yes | 14 | [Public composition tests](../tests/http/test_public_composition.py) cover the stable API; HTTP/SSE, experimental WebSockets, OpenAPI, documentation UIs and filtered Explorer are implemented. Third-party provider extension and JSON discovery remain internal. |
| `agnara-mcp` | `IMPLEMENTED` | yes | 20 | [Pinned SDK tests](../tests/mcp/test_sdk_conformance.py) cover bounded tool discovery/invocation. No MRTR resumption, Tasks extension or packaged network-transport lifecycle; see the MCP table and the [conformance evidence](MCP_TOOLS.md#conformance-evidence). |
| `agnara-cli` | `IMPLEMENTED` | yes | 4 | [Project generation tests](../tests/cli/test_project_create.py) and `tests/cli/` cover scaffolding and introspection. Static `doctor` diagnostics are available; an explicit runtime mode checks composition and manifest app registration. A development-server command remains absent. |
| `agnara-telemetry` | `IMPLEMENTED` | yes | 2 | [Metrics](../tests/telemetry/test_metrics.py) and [tracing tests](../tests/telemetry/test_tracing.py) cover explicit hooks. SDK/provider/exporter setup, propagation and shutdown remain host-owned. |
| `agnara-a2a` | `EXPERIMENTAL` | yes | 8 | Provisional since 1.0.4. [Surface tests](../tests/a2a/test_a2a_surface.py) drive the ADR 0098 complete-result profile through the pinned official client in process: one capability per surface, JSON-RPC at revision 1.0, no tasks, streaming or push notifications. Every export is `provisional` (ADR 0099). [Runnable guide](A2A_SERVICE.md) and installed-wheel consumers run in the cross-platform test matrix. [Loopback tests](../tests/a2a/test_a2a_network.py) measure Uvicorn 0.52.4/h11, including disconnects and graceful shutdown. Post-entry peer disconnect relies on kernel deadline cleanup, not immediate request cancellation; no A2A support is claimed. |
| `agnara-events` | `EXPERIMENTAL` | yes | 19 | Provisional under ADR 0101/0103. Inbound CloudEvents 1.0 structured-mode decoder, 13-outcome manual settlement, cooperative shutdown and opt-in AsyncAPI 3.1.0 / Draft-07 projection; zero broker dependencies. Covered by `tests/events/`, [inbound guide](EVENTS_INBOUND.md) and a live RabbitMQ 4.2.5 / `aio-pika` 9.6.1 round-trip fixture; no event publishing, binary mode, batching, streaming or confirmation channel is supported. |

The [Events compatibility review](rfc/0011-event-initial-projection.md#compatibility-review-2026-12-10)
retained provisional status for the adapter's public surface. A stability
proposal requires wider host and upgrade evidence.

`IMPLEMENTED` means the stated contract works with test evidence; it does not
mean every proposed feature or roadmap item is complete. Five packages expose
implemented, bounded public surfaces. A2A and Events have experimental,
provisional surfaces; neither is a stable adapter, even though
all seven distributions can be built, installed and imported.

Package verification starts with `scripts/check_distributions.py`, which
checks the seven-package publication inventory, metadata, exact core pins,
public imports and installed artifacts. The
[public-surface tests](../tests/architecture/test_public_api_surface.py) enforce
the governed inventory, and [package-boundary tests](../tests/architecture/test_package_boundaries.py)
check dependency direction. These checks complement the behavioral suites;
a successful build alone is not completion evidence. Reproduce validation
with the commands in [QUALITY_GATES.md](../QUALITY_GATES.md).

All seven distributions are published at 1.1.0. Changes since then are listed
under `[Unreleased]` in [the changelog](../CHANGELOG.md). The
[reference manual](../index.html) still covers 1.0.4.

Every distribution's public surface is classified in
`docs/public-api.json` and enforced in both directions by the release gate:
193 classified exports across 13 modules: 166 `stable`, the 8 `provisional`
`agnara_a2a` names, and the 19 `provisional` `agnara_events` names. Those
entries are import paths rather than distinct symbols: 193 names are reachable
at 193 canonical paths,
because a name is classified once per module it can be imported from.
`agnara-cli` has four governed names; implementation helpers are not public
imports (ADR 0076).

`agnara-http` declares fourteen stable names that compose
capabilities, compile an ASGI 3 application, project OpenAPI and publish the
reviewed documentation profile. `docs/HTTP_COMPOSITION.md` is the supported
guide.

Third-party provider extension and the discovery endpoint remain internal.
The fourteen public exports follow the 1.x compatibility contract.

## Kernel — `agnara`

| Subsystem | Status | Evidence and limits |
| --- | --- | --- |
| Capability declaration and metadata | `IMPLEMENTED` | Effects, risk, confirmation, idempotency and scopes. |
| Capability identity | `IMPLEMENTED` | `<namespace>.<name>`; namespace is the owning app. ADR 0065. |
| Capability registry and freeze | `IMPLEMENTED` | ADR 0005. Registration closes at `compile()`. |
| App / bounded-context model | `IMPLEMENTED` | `App`, `AppDescriptor`, `Agnara.include`. ADR 0011, ADR 0065. |
| Duplicate app identity detection | `IMPLEMENTED` | `DuplicateAppError`. |
| Schema port | `IMPLEMENTED` | ADR 0004. Standard-library adapter ships; Pydantic and msgspec remain experiments. |
| Dependency injection | `IMPLEMENTED` | Compiled graph, `SINGLETON` and `INVOCATION` scopes, sync/async providers and generators with teardown. |
| Execution plan compilation | `IMPLEMENTED` | ADR 0005, ADR 0025. Startup-time schema, dependency and policy compilation. |
| Direct invocation | `IMPLEMENTED` | `invoke_result`; canonical `Success`/`Failure`. ADR 0022. |
| Canonical failure vocabulary | `IMPLEMENTED` | Ten codes. Transport-neutral. |
| Deadlines | `IMPLEMENTED` | Enforced with `asyncio.timeout_at`, mapped to `FailureCode.TIMEOUT`. |
| Cancellation | `IMPLEMENTED` (propagation only) | `CancelledError` is never caught or translated. There is no cooperative cancellation API and no disconnect signal. |
| Policy engine | `IMPLEMENTED` | Pre-handler evaluation, scopes, principals, confirmation. ADR 0024. |
| Confirmation requirements | `IMPLEMENTED` | Declaration and verification; no durable pending-approval state. |
| Telemetry hooks | `IMPLEMENTED` | Start and terminal events. ADR 0023. No span model in the kernel. |
| Unified exposure model | `IMPLEMENTED` | `agnara.exposure`: neutral identity, per-surface adapter compilation, one frozen availability registry. ADR 0070. Both shipped adapters go through it. |
| Introspection snapshot | `IMPLEMENTED` | Versioned, frozen, no runtime objects reachable. ADR 0045. Exposures are derived from the frozen exposure registry. |
| Discovery visibility | `IMPLEMENTED` | Per-field publication decisions. ADR 0046. |
| Execution identity | `IMPLEMENTED` | ADRs 0087, 0088 and 0091. Each `ExecutionContext` owns an opaque runtime-generated identity; direct idempotency reuse adopts the claimed logical identity while each lifecycle invocation retains a fresh telemetry `invocation_id`. Caller metadata cannot choose it. HTTP returns only the generated identity in `agnara-execution-id`; HTTP/MCP request IDs are bounded untrusted correlation only, never execution selection, authority or idempotency proof. |
| Idempotency | `IMPLEMENTED` for explicit direct complete-result invocation; `PLANNED` for adapter projections | ADRs 0089 and 0091 define atomic capability/principal/key/fingerprint transitions and an explicit `ExecutionContext` option. An `Idempotency.YES` direct capability claims before dependencies and handler work, reuses completed successes, abandons failures/cancellation, and fails closed on store or stale-codec errors. The reusable store conformance suite fixes TTL start and inclusive expiry semantics, deterministic races and bounded cleanup; the in-memory reference store remains process-local. HTTP/MCP accept no idempotency key or selector. |
| Streaming results | `IMPLEMENTED` (kernel and HTTP SSE); `EXPERIMENTAL` (WebSockets) | ADR 0084, ADR 0085, ADR 0086, ADR 0104, RFC 0009. `open_stream` owns a declared async generator: pull-based demand with no kernel buffer, policy and input validation before the first unit, `StreamInterrupted` for failure after output, and an explicit `StreamTerminal`. `output=...` declares and validates each unit before delivery; omitted output is the intentional unconstrained `Any` contract. `Http.sse` projects it over HTTP with a delayed response start, one `message` event per unit, an explicit terminal event and owned disconnect handling; `Http.websocket` (experimental) projects it over ASGI 3.0 WebSockets with fail-closed `Origin` validation and pre-accept first pull. MCP, A2A and events do not project it. |
| Audit trail | `PLANNED` | The word appears in docstrings; there is no audit system. |
| Capability-to-capability composition | `IMPLEMENTED` for same-snapshot complete results | ADR 0093. `CapabilityRuntime` accepts one frozen capability snapshot and only its identity-matching compiled plans, then injects an invocation-scoped `CapabilityInvoker`; each child has fresh identity/context and its own policy, confirmation, validation and DI lifecycle. A child receives a detached direct actor and only a bounded correlation label: parent confirmation/idempotency, raw invocation metadata and delegation evidence do not cross. Deadline may only shorten, cancellation propagates through nested work, and direct/indirect recursion or depth exhaustion are refused before the next effect. A streaming target returns a canonical conflict before producer start; a streaming parent cannot receive an invoker. Delegation, stream and cross-app composition remain unsupported. |
| Multi-tenancy | `RESEARCH` | No tenant concept anywhere in the kernel. |
| Conventional CPython | `IMPLEMENTED` | Supported on 3.14 and 3.15. [Tested platforms](../PERFORMANCE.md#python-315-support-review). |
| Free-threaded Python | `EXPERIMENTAL` | CPython 3.15t has disabled-GIL coverage with a reduced [Windows ecosystem suite](research/python-315-validation.md#free-threaded). |

## HTTP — `agnara-http`

| Subsystem | Status | Notes |
| --- | --- | --- |
| ASGI boundary | `IMPLEMENTED` | `http` and `lifespan` scopes. ADR 0041. |
| Lifespan bridge | `IMPLEMENTED` | ADR 0029. |
| Routing | `IMPLEMENTED` | Compiled route registry. ADR 0034. |
| Request binding | `IMPLEMENTED` | Path, query, header, JSON body, cookie, form field and file upload. ADR 0026, ADR 0072. Repeated values and collections are refused by decision. |
| Response serialization | `IMPLEMENTED` | Deterministic success responses. ADR 0027. |
| RFC 9457 problem responses | `IMPLEMENTED` | ADR 0028, ADR 0030. |
| OpenAPI projection | `IMPLEMENTED` | Deterministic input/output projection, pinned against a fixture. HTTP uses compiled output schemas for published 200 JSON bodies (proposed ADR 0097); Any stays unconstrained, HEAD/204 stay bodyless and SSE operations are omitted. ADR 0032 and the HTTP composition guide. |
| Documentation providers | `IMPLEMENTED` | Swagger UI, ReDoc and Scalar, vendored and version-pinned. ADR 0036-0040. |
| Discovery endpoint | `IMPLEMENTED` | ADR 0049. |
| Explorer | `IMPLEMENTED` | Read-only shell. ADR 0052. |
| Exposure compilation | `IMPLEMENTED` | Public `Http.compile()` derives neutral records from the compiled route table. ADR 0070, ADR 0071. |
| Public composition API | `IMPLEMENTED` | Fourteen stable exports compose and compile an ASGI application through supported entry points. ADR 0071. |
| Cookies, forms, multipart, uploads | `IMPLEMENTED` | Public binding sources with bounded in-memory bodies and multipart part count. ADR 0072. |
| SSE streaming projection | `IMPLEMENTED` | ADR 0085. `Http.sse` is a GET-only, bounded projection with delayed response commitment, one message per unit, one explicit terminal event, no replay/keepalive policy, pull-based demand and owned disconnect cleanup. `tests/http/test_sse.py` supplies ASGI conformance evidence. |
| WebSockets | `EXPERIMENTAL` | ADR 0104. `Http.websocket` projects one streaming capability over ASGI 3.0 WebSockets with fail-closed `allowed_origins` validation, handshake-bound inputs (`PATH`, `QUERY`, `HEADER`, `COOKIE`), pre-accept first pull, UTF-8 JSON text frames (`unit`, `terminal`, `interrupted`), a `65_536`-byte default `max_frame_bytes` ceiling, pull-coupled `send`/`receive` cancellation, and no subprotocol negotiation or OpenAPI projection. Covered by `tests/http/test_websocket.py` (ASGI + RFC 6455 TCP loopback). |
| Middleware / interceptors | `DEFERRED` | No extension point, deliberately: ADR 0072 keeps cross-cutting concerns at the ASGI layer, which already wraps an `HttpApplication`. |
| CORS, compression, static files, proxy headers, trusted hosts | `DEFERRED` | None present. ADR 0072 records where each belongs instead: the reverse proxy, the ASGI server, or ASGI middleware around the application. |
| Content negotiation, conditional and range requests | `RESEARCH` | None present. |
| HTTP/2, HTTP/3 | `RESEARCH` | A server concern today; no Agnara position recorded. |

## MCP — `agnara-mcp`

| Subsystem | Status | Notes |
| --- | --- | --- |
| Tool projection | `IMPLEMENTED` | ADR 0043, ADR 0044. |
| Exposure surface | `IMPLEMENTED` | `Mcp(app, surface=...)` and `compile_surface()` contribute neutral records. ADR 0070. |
| Tool invocation dispatch | `IMPLEMENTED` | |
| Schema mapping | `IMPLEMENTED` | |
| Result projection | `IMPLEMENTED` | Canonical results into MCP shapes. |
| Interaction-required projection | `IMPLEMENTED` | Confirmation becomes a form-mode elicitation request; returned client input is not verified confirmation evidence. No resumption path. |
| Authorization and principal mapping | `IMPLEMENTED` | |
| Protocol version pinning | `IMPLEMENTED` | ADR 0010. |
| Task boundary | `DESIGNED` | ADR 0042 decides the boundary; no multi-round-trip runtime. |
| Resources, prompts | `RESEARCH` | Whether capabilities map to them coherently is undecided. |
| Progress, sessions, notifications | `PLANNED` | |
| Streamable HTTP, stdio transports | `PLANNED` | Application-owned SDK hosting is not a packaged Agnara transport lifecycle; current conformance uses in-process streams. |
| Sampling, general elicitation | `RESEARCH` | The narrow confirmation projection above does not implement general interactions or sampling. |
| Pagination | `PLANNED` | Current `tools/list` returns one complete filtered startup snapshot and rejects supplied cursors. |

## Other surfaces

| Subsystem | Status | Notes |
| --- | --- | --- |
| CLI scaffolding | `IMPLEMENTED` | `project create`, `app create`, architectures, `--with`, profiles, aliases. |
| CLI introspection | `IMPLEMENTED` | `apps`, `inspect`, `graph`, `schema openapi`, `context`. |
| CLI static diagnostics | `IMPLEMENTED` | `doctor` reports interpreter, manifest, contained app paths and synchronized installed HTTP/MCP metadata without imports or writes. Proposed ADR 0096. Runtime registration, DI cycles, protocol configuration, architecture rules, transitive dependencies and the manifest Python constraint remain unchecked. |
| CLI runtime composition diagnostics | `IMPLEMENTED` | Opt-in `doctor --runtime` imports and compiles a trusted explicit target and compares declared app names and available descriptor modules with registered apps. No invocation or host startup. |
| Project manifest | `IMPLEMENTED` | `agnara.toml`. ADR 0059. No schema version field yet. |
| Telemetry bridges | `IMPLEMENTED` | Optional OpenTelemetry metrics and spans. `tests/integration/telemetry/` proves one FastAPI 0.141.1 host trace with nested capability spans, concurrent isolation, stream terminal closure and redaction using SDK 1.45.2 in-memory export. Host extraction, providers, exporters and shutdown remain application-owned; compilation, nested invocation and streaming are additionally proven in an interpreter where `opentelemetry` is unimportable. No network-exporter or framework-support claim follows. ADR 0054-0058. |
| A2A | `EXPERIMENTAL` | ADR 0098 complete-result profile behind provisional `agnara_a2a` exports (ADR 0099); official-client in-process and bounded Uvicorn/h11 loopback evidence. The unwrapped host relies on kernel deadline cleanup after a post-entry peer disconnect. The opt-in [application-owned recipe](A2A_SERVICE.md#try-the-opt-in-recipe) adds cooperative disconnect cancellation with exact-source installed-wheel/host evidence; it is not a public API or support promotion. Tasks, streaming, push notifications, extended or signed cards and other bindings are absent. |
| Events / AsyncAPI | `EXPERIMENTAL` | ADR 0101/0103 provisional inbound CloudEvents 1.0 structured-mode consumer and opt-in AsyncAPI 3.1.0 / Draft-07 projector (`agnara_events`); broker SDKs and retry topology stay host-owned. No event publication, binary mode, batching or stability commitment. |
| Tasks and durable execution | `RESEARCH` | No package, no abstraction. |
| Workflows | `RESEARCH` | Whether Agnara should own one is undecided. |
| Realtime | `RESEARCH` | |
| Testing utilities | `PLANNED` | No first-party harness; the repository tests the framework, not applications built on it. |
| Plugin system | `RESEARCH` | No discovery, loading or trust model. |
| Persistence, cache, queue and scheduler integrations | `RESEARCH` | No shipped port, adapter or runtime dependency. `tests/integration/persistence/` is an optional SQLAlchemy 2.0.54/SQLite fixture that proves host-owned `Session` and transaction decisions around the existing DI boundary; it does not make Agnara an ORM or claim PostgreSQL, async-session, migration, cache, queue or scheduler support. |
| Framework embedding contract | `IMPLEMENTED` | ADR 0094's async complete-result boundary uses the shipped runtime. Version-pinned Starlette, FastAPI, Django and Litestar fixtures exercise it without adding a framework dependency or broad support claim. |
| Side-by-side composition with an external framework | `EXPERIMENTAL` | `tests/integration/starlette/` exercises native and direct-runtime routes in one Starlette 1.6.0 lifespan. `tests/integration/fastapi/` adds FastAPI 0.141.1 native dependency/security, exception and middleware ownership, direct invocation, idempotency, composition, disconnect cancellation and explicitly coordinated mounted HTTP/SSE projection. Both are optional fixtures: neither claims integration support, automatic mounted-lifespan handling, OpenAPI merging nor release-gate closure. |
| Host-diversity fixture | `EXPERIMENTAL` | `tests/integration/litestar/` exercises the same public embedding boundary in Litestar 2.24.0, including host-owned canonical-result/status serialization. It is selected conditional evidence, not Litestar or Flask support. |
| Second shipped schema adapter | `RESEARCH` | Pydantic and msgspec remain `experiments/`; neither is packaged or supported. |
| Typed client generation | `RESEARCH` | |
| Native acceleration | `DEFERRED` | ADR-level position: only after measured bottlenecks. |

## Quality infrastructure

| Subsystem | Status | Notes |
| --- | --- | --- |
| Lint, format, type check | `IMPLEMENTED` | Ruff and ty, enforced in CI. |
| Test suite | `IMPLEMENTED` | Unit, architecture, contract, conformance, integration and release tiers. |
| Architecture enforcement tests | `IMPLEMENTED` | Package boundaries, import direction, introspection field decisions, generated-app layering. |
| Cross-platform CI | `IMPLEMENTED` | Linux, macOS, Windows. |
| Packaging gate | `IMPLEMENTED` | Builds and inspects all seven wheels/sdists, then installs all seven wheels outside the workspace with first-party index access disabled. |
| Release readiness program | `IMPLEMENTED` | Evidence expires against the commit it was recorded on. |
| Benchmarks | `IMPLEMENTED` | Seven benchmark programs are inventoried in [Performance](../PERFORMANCE.md#coverage). `runtime_paths.py` covers registration/freeze, compilation, DI, policies, identity, idempotency, composition, embedding and stream phases. |
| Performance budgets | `IMPLEMENTED` | `docs/performance/budgets.json` holds 15 calibrated core limits enforced by `scripts/check_performance_budgets.py`. CI first proves a synthetic over-budget artifact fails. Each release still needs current CI evidence and review. |
| Property testing and fuzzing | `IMPLEMENTED` | Bounded, derandomized property and fuzz regression lanes cover routing, schemas, dependency graphs, capability identity and idempotency; they are not continuous fuzzing or formal verification. |
| Protocol conformance suites | `IMPLEMENTED` | The MCP adapter runs its version-pinned SDK/conformance coverage in CI. This is adapter-level evidence, not an upstream network-transport suite or a claim of complete protocol conformance. |
| Security scanning, SBOM, signing | `IMPLEMENTED` | CI runs CodeQL; release builds create and verify deterministic CycloneDX SBOMs and artifact digests. Trusted Publishing and PEP 740 attestations remain actions of an authorized release, not evidence that one has occurred. |
| Documentation consistency checks | `IMPLEMENTED` | This table is machine-checked where possible. |

## How to change this file

Change the code first. A status here is a claim about the repository, and the
consistency test exists so that the claim cannot outlive the code that made it
true. When a subsystem's status changes, the pull request that changes the
behaviour is the one that updates this row.
