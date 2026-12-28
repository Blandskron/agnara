# Interoperability and Composition

Agnara's kernel is transport neutral. The application compiles a capability
snapshot and invokes it through the same policy, validation and dependency
path whether the outer caller is Python, HTTP, MCP or a host framework.
Integration does not transfer authentication, routing, persistence or lifecycle
ownership into the kernel.

## Supported contract

The shipped contract is an explicit asynchronous bridge from plain input
values and a host-verified `Principal` to a compiled `CapabilityRuntime`.
It returns canonical `Success` or `Failure`. The host owns credential
verification, native routes, result mapping, sessions, transactions, connection
lifecycle and telemetry export. It never binds raw request, response, ORM,
session, credential or tracing objects into capability inputs or DI.

| Mode | Outer owner | Boundary |
| --- | --- | --- |
| Standalone | Agnara composition root | Compile and invoke with the kernel alone. |
| Agnara host | Agnara composition root | Reach infrastructure through application-owned ports. |
| Embedded Agnara | External host | Invoke an explicit runtime handle from a host route or task. |
| Side-by-side | External host | Keep native routes and Agnara exposures in one owned lifespan. |

A frozen registry and its plans can be shared. A live runtime and DI container
belong to one event loop; concurrent tasks on that loop are supported, while
cross-loop and cross-thread calls are not. Cancellation propagates. Closing one
runtime does not close another application. Nested calls use the same compiled
snapshot and re-evaluate authority. Idempotency is never authorization to retry.

The kernel imports no FastAPI, Starlette, Django, Litestar, ORM, MCP SDK or
OpenTelemetry SDK. HTTP and MCP are explicit adapter distributions. The
standard-library schema adapter ships in the kernel; optional Pydantic and
msgspec experiments are not packaged schema adapters.

## Validated integration evidence

The [Django async-view guide](DJANGO_EMBEDDING.md) and
[runnable example](../examples/django_embedding.py) exercise native views with
`AsyncRequestFactory` and an explicit application-owned async lifecycle.
Tests cover context isolation, cancellation and same-loop resource cleanup;
this fixture bypasses URL resolution, middleware and server startup.

The [Litestar embedding guide](LITESTAR_EMBEDDING.md) and its
[runnable example](../examples/litestar_embedding.py) demonstrate native host
identity, explicit JSON/outcome mapping and same-loop resource ownership.
Tests cover concurrent context isolation, propagated cancellation and
exceptional lifespan exit; this is optional pinned fixture evidence.

The [Starlette embedding guide](STARLETTE_EMBEDDING.md) and its
[runnable example](../examples/starlette_embedding.py) demonstrate native host
authentication, input/outcome mapping and same-loop resource ownership. Tests
exercise concurrent context isolation, cancellation and exceptional host exit;
this remains an optional pinned fixture rather than a general support tier.

The [SQLite persistence guide](SQLITE_PERSISTENCE.md) demonstrates an
application ledger port, explicit commit/rollback decisions over canonical
outcomes and cancellation, and session/engine cleanup. Its
[runnable example](../examples/sqlite_persistence.py) uses a small sequential
synchronous SQLite fixture; it does not introduce an ORM adapter or concurrent
session-sharing contract.

The [FastAPI embedding guide](FASTAPI_EMBEDDING.md) walks through the
[runnable example](../examples/fastapi_embedding.py), with example-level
tests for host authentication, policy refusal, concurrent context isolation
and runtime shutdown on the host loop.

These are executable repository fixtures, with pinned optional dependencies.
They validate the narrow contract shown, not a general support promise for
every feature or version of the host product.

| Evidence | What it exercises | Boundary |
| --- | --- | --- |
| `tests/reference_apps/standalone.py` | Core invocation, nested calls, direct idempotency, streaming, cancellation and telemetry. | No external framework required. |
| `tests/reference_apps/host_sqlite.py` and `tests/integration/persistence/test_sqlalchemy_sqlite.py` | SQLAlchemy + SQLite through an application `Ledger` port. | Host owns session and transaction. |
| `tests/integration/starlette/` | Native and embedded routes in one lifespan. | No implicit host-object injection. |
| `tests/integration/fastapi/` and `tests/reference_apps/embedded_fastapi.py` | Host authentication mapping, native routing and complete-result bridge. | Unknown credential fails closed. |
| `tests/reference_apps/side_by_side_fastapi.py` | Native FastAPI routes beside a compiled `agnara-http` surface. | Host explicitly coordinates lifespan; OpenAPI tables are not merged. |
| `tests/integration/django/` | Django-owned request and response mapping. | No Django dependency in core. |
| `tests/integration/litestar/` | Litestar-owned result serialization and same-loop runtime/resource lifespan. | Optional fixture evidence only. |
| `tests/integration/telemetry/` | OpenTelemetry metrics and spans in a shared host. | Host owns SDK and exporter. |
| `tests/conformance/test_host_harness.py` | Shared lifecycle, context, policy and cleanup assertions across host fixtures. | A fixture is not a support tier. |
| `tests/integration/test_surface_agreement.py` | Direct, HTTP and MCP projections of the same capability. | Transport policy cannot weaken core policy. |

The standalone consumer waits for actual producer entry before cancelling
its stream. A task group joins that work before runtime shutdown, and its
caller distinguishes requested child cancellation from cancellation of the
consumer itself. Focused regressions cover owner cancellation before the join
and at child completion, runtime-close order and no surviving tasks. The same
self-contained consumer runs against installed candidate wheels below; those
race regressions remain separate checkout evidence. This is cooperative local
stream cancellation, not transport disconnect, repeated-cancellation or durable
execution evidence.

## Installed candidate-wheel guide coverage

`tests/release/test_integrated_dogfooding.py` builds all seven candidate wheels,
installs them together in a fresh Python 3.14 environment with first-party index
access closed, audits public imports and verifies installed-package provenance.
It runs standalone, SQLite host, embedded and side-by-side FastAPI consumers,
then copies the exact guide sources into an external directory and runs them
under Python `-I` with bounded subprocess timeouts. Optional host/SDK fixture
versions stay pinned outside distributable dependencies.

| Exact guide | Checked behavior | Evidence boundary |
| --- | --- | --- |
| [Starlette](../examples/starlette_embedding.py), [Litestar](../examples/litestar_embedding.py), [Django](../examples/django_embedding.py) | Parsed JSON/status for success, denial, credentials, malformed/invalid input and native health; only authorized effects and ordered audit/runtime cleanup. | In-process host fixtures; no network server or production authentication. |
| [FastAPI](../examples/fastapi_embedding.py) | Parsed outcomes and acceptance/rejection of bounded correlation labels. | Printed outcomes do not independently prove cleanup; lifecycle tests remain separate. |
| [SQLite](../examples/sqlite_persistence.py) | Canonical success/refusal/failure/cancellation, fresh-observer rows, rollback and ordered port/runtime/session/engine teardown. | Sequential local fixture, not concurrent session sharing or a durable store adapter. |
| [MCP tools](../examples/mcp_tools.py) | Official-client discovery order/cache hints, closed schemas, text/structured envelopes, refusal/errors/redaction and provider/connection cleanup. | Anonymous in-process dispatcher; no sockets, JSON-RPC framing, OAuth or wider conformance. |
| [HTTP SSE](../examples/http_sse.py) | Independent complete-frame decoding, units/counts, terminal/problems/redaction, disconnect, empty stream and producer/provider order without prefetch. | In-memory ASGI capture; no socket chunk parsing, reconnect or replay. |
| [HTTP WebSockets](../examples/http_websocket.py) | Experimental ADR 0104 projection: fail-closed `Origin` rejection, pre-accept policy/input/first-pull refusal, UTF-8 JSON `unit`/`terminal`/`interrupted` frames, close codes (`1000`/`1008`/`1011`), redaction and disconnect cancellation with DI teardown. | In-memory ASGI capture and `tests/http/test_websocket.py` RFC 6455 TCP loopback; no subprotocol negotiation, Option B body framing, or stability commitment. |
| [Schemas](../examples/schema_contracts.py) | Typed Python/JSON/default outcomes, serialization, input identity, unchanged wire data, error paths and complete compiled schemas. | Standard schema adapter only; container closure, policy/materialization order and cancellation remain separate checkout evidence. |
| [Dependencies](../examples/dependencies.py) | Refusals, singleton reuse, distinct invocation resources, shared branch identity and closed flags; event-gated child cancellation with handler/invocation/singleton teardown order. | Local resources on one event loop; owner-cancellation, cleanup failures and repeated-cancellation behavior remain outside this candidate-wheel observation. |
| [Telemetry](../examples/invocation_telemetry.py) | Six outcomes, observer-failure isolation, paired unique attempt/execution IDs, correlation, field sets, duration/count contracts and payload privacy. | Local synchronous observers; container closure remains separate checkout evidence, with no exporter/production collector claim. |
| [Deadlines](../examples/deadlines.py) | Exact success/refusal/timeout/child cancellation and ordered handler/resource teardown. | Cooperative cancellation permits synchronous entry before the first suspension; owner cancellation/container closure remain separate checkout evidence, not hard timing guarantees. |
| [Confirmation](../examples/confirmation.py) | Nine outcomes, complete interaction envelopes, rejected metadata/forgery/input/actor/scope/replay/expiry and approved effect/cleanup trace. | Local single-loop authority; broader exact-binding/atomic contender and verifier-exception tests remain separate checkout evidence. No authenticated human or durable/multi-process approval service. |
| [Introspection](../examples/introspection.py) | Source descriptors, five complete filtered publications, redaction, detached JSON, independent invocation authority and effect/cleanup order. | Compiled descriptions and direct calls; no served discovery/OpenAPI/Explorer/MCP endpoint, authentication, network, browser or thread-safety evidence. |
| [Direct idempotency](../examples/direct_idempotency.py) | Exact sequential receipts/refusals, principal isolation and two effects; event-gated concurrent in-progress refusal and denial, later receipt/identity reuse and exactly one effect. | One process and event loop; no threads, multiple workers, durable persistence, lease expiry, restart, HTTP/MCP-selector or independent resource-close evidence. |
| [Nested invocation](../examples/nested_invocation.py) | Exact authorized summary, explicit successful fallback for child denial, parent/no-scope refusal before effects, distinct root execution identities and ordered independent handler traces. | Sequential complete-result calls in one compiled application per case; no independent child identity/context, resource-close, cancellation, delegation or cross-application evidence from this guide consumer. |
| [Direct streaming](../examples/direct_streaming.py) | Seven ordered typed unit/count/terminal/refusal observations, exact redacted failures, demand and producer/provider traces, plus propagated caller cancellation and cleanup without surviving tasks. | Local direct Python stream owner; independent container-close/deadline checks remain checkout evidence, with no network backpressure, durable resumption or cross-task sharing claim. |
| [Inbound events](../examples/events_inbound.py) | CloudEvents 1.0 acceptance (`9007199254740993`), canonical `CONFLICT`, lexical `2.0` and mismatched-type refusals without `Ledger` acquisition, redacted `internal_failure` release, shutdown cancellation cleanup before `delivery.release` and detached AsyncAPI 3.1.0 projection. | In-memory `DeliverySource` fixture under provisional ADR 0101/0103 exports; live RabbitMQ 4.2.5 / `aio-pika` 9.6.1 round trips remain a separate Docker experiment, with no event publishing, batching or stability commitment. |

The fixture tests in `tests/release/` check output, redaction and execution
traces. The separate `tests/reference_apps/nested_resource_lifecycle.py`
consumer proves child resource isolation and cleanup. The
[side-by-side FastAPI fixture](../tests/reference_apps/side_by_side_fastapi.py)
exercises the ASGI handshake and cancellation scenarios.

## Experimental

The Pydantic and msgspec adapters in `experiments/` are research examples.
Host fixtures may demonstrate an application pattern without creating an
official integration package. Every new adapter must define ownership,
authority, failure translation, cancellation, cleanup and a conformance lane
before support is claimed.

## Research and unsupported boundaries

There is no generic host facade, synchronous embedding bridge, automatic
mounted-child lifespan management, OpenAPI merge, automatic retry, durable
idempotency store, cross-application invocation or delegated authority.
MCP, A2A and event streaming are not projections of the kernel stream; `Http.websocket` (ADR 0104) is an `EXPERIMENTAL` ASGI 3.0 stream projection without stability commitments (see [HTTP WebSockets](HTTP_COMPOSITION.md#websocket-example)).
`agnara-a2a` has a provisional complete-result surface (ADR 0099),
with in-process and a bounded real-loopback Uvicorn/h11 fixture. Peer disconnect
after handler entry relies on deadline cleanup; this is not a supported host
integration. See the [A2A guide](A2A_SERVICE.md#real-loopback-host-evidence).
`agnara-events` exposes a provisional ADR 0101/0103 inbound CloudEvents 1.0
structured-mode consumer and opt-in AsyncAPI 3.1.0 / Draft-07 projection,
verified by installed candidate wheels and a live RabbitMQ 4.2.5 / `aio-pika`
9.6.1 fixture; broker SDKs stay host-owned, and event publishing, batching,
binary mode and stability commitments remain absent. See the
[inbound events guide](EVENTS_INBOUND.md). GraphQL, gRPC,
task queues and workflow engines require separate contracts before
implementation.

The [maturity matrix](MATURITY.md) owns current subsystem claims;
[architecture](../ARCHITECTURE.md), [security](../SECURITY.md) and
[public API policy](PUBLIC_API.md) own their respective contracts.

## Starlette and Litestar order examples

The [Starlette](STARLETTE_EMBEDDING.md) and [Litestar](LITESTAR_EMBEDDING.md) examples share the following behavior for `POST /orders`.

`authenticate()` recognizes demonstration bearer tokens. Alice receives
`orders:read`; Bob is authenticated without that scope. Unknown credentials,
missing credentials and other schemes yield 401 at the host boundary. Replace
this token dictionary with trusted production verification; clients must never
choose their granted scopes or confirmation evidence.

| Case | Host status | Error or value |
| --- | --- | --- |
| Alice submits an integer | 200 | `{"order_id":7}` |
| Bob submits an object | 403 | `forbidden` |
| Missing/unknown credential | 401 | `unauthenticated` |
| Malformed JSON or non-object body | 400 | `malformed_json` or `object_required` |
| Missing/string `order_id` | 422 | `invalid_input` |
| Handler failure | 500 | `internal_failure` |

### Resource ownership

`build_host()` retains a `State` handle in its composition closure. The async
lifespan declares and freezes capabilities, binds the application audit port,
compiles execution plans and constructs the live container/runtime on its loop.
Each route call creates a fresh invocation/context over that container.

The audit provider is an async singleton generator. The runtime closes it at
lifespan exit, then the host clears its runtime/container handles. The audit is
an in-memory application fixture, not durable storage or a transaction API.
Its events observe loop identity in host state; no event loop is injected into
a business handler.

Await each call, or use owned concurrent work such as `asyncio.TaskGroup`.
Drain calls, or cancel and await them, before runtime shutdown. Never share a
live container/runtime across loops or OS threads, and never nest `asyncio.run`
inside a route. Cancellation propagates instead of becoming an HTTP success
or canonical failure. The lifespan's `finally` closes resources on normal and
exceptional host exit.

### Error mapping

`failure_response()` maps forbidden/input/timeout/conflict outcomes to
403/422/504/409; other outcomes use the example's 500 fallback. It publishes only
the canonical code, never failure details or private diagnostics. These are
application-owned mappings for this example, not framework HTTP semantics or
a complete mapping for every policy interaction. Extend the mapping explicitly
when adding capabilities with other outcomes.
