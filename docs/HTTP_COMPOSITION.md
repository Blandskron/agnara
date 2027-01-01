# Serving Capabilities over HTTP

Run the [SSE](#sse-example) or [experimental WebSocket](#websocket-example) example. For local consumption, see [direct streaming](DIRECT_STREAMING.md).

How an application exposes Agnara capabilities over HTTP, using only public
API. Every import on this page is one an application may write; nothing here
reaches into an underscore-prefixed module, and
`tests/architecture/test_public_http_surface.py` fails if this page ever does.

`docs/API_DESIGN.md` records public design constraints and
`docs/PUBLIC_API.md` owns its stability. This page owns the supported path and
its limits.

## The whole public surface

Fourteen names, from `agnara_http`:

| Name | What it is |
| --- | --- |
| `Http` | Declare which capabilities one named HTTP surface exposes, and compile it. `get`, `post`, `put`, `patch`, `delete` and `route` project a complete result; `sse` and `websocket` project a stream. |
| `HttpApplication` | The compiled result: an immutable ASGI 3 application. |
| `Binding` | Read one capability input from one place in the request. |
| `BindingSource` | Which place: `PATH`, `QUERY`, `HEADER`, `BODY`, `COOKIE`, `FORM`, `UPLOAD`. |
| `OpenApiInfo` | OpenAPI document metadata. |
| `OpenApiOperation` | The per-operation decision to publish, and its metadata. |
| `HttpDocumentation` | Independent OpenAPI schema and built-in documentation UI selections. Its default is local Swagger UI at `/docs` plus `/openapi.json`. |
| `OpenApiSchema` | A configurable OpenAPI publication path. |
| `SwaggerUI`, `Scalar`, `ReDoc` | The built-in documentation renderer selections. |
| `DocumentationAssets` | Verified local assets or an explicit exact-origin CDN permission. |
| `HttpExplorer` | The separately authorized, read-only capability explorer. |
| `HttpDefinitionError` | One composition mistake, raised at startup. |

Everything else in `agnara_http` is underscore-prefixed and carries no
compatibility promise. If you find yourself needing one, that is a missing
public API and worth an issue — it is exactly the kind of finding the baseline exists to
surface.

All fourteen names are stable public API for the 1.x line. Their canonical
import path is `agnara_http`; `agnara_http.composition` remains an
implementation module, not a second supported import path.

Ordinary routes require a complete result. Use `Http.sse` or
`Http.websocket` for a capability declared with `streaming=True`. None of
these routes supplies a `CapabilityInvoker`. In the current checkout,
`Http.compile()` raises `HttpDefinitionError` if a routed handler requests
one. Keep [nested calls](API_DESIGN.md#nested-invocation) on a direct
`CapabilityRuntime` and expose only compatible handlers.

## A complete application

```python
import asyncio
from typing import Any

from agnara import Agnara
from agnara.di import DIRegistry, Scope, provider
from agnara_http import (
    Binding,
    BindingSource,
    Http,
    HttpDocumentation,
    OpenApiInfo,
    OpenApiOperation,
)


class Ledger:
    def record(self, sku: str) -> str:
        return f"recorded {sku}"


@provider(scope=Scope.SINGLETON)
def provide_ledger() -> Ledger:
    return Ledger()


dependencies = DIRegistry()
dependencies.bind(Ledger, provide_ledger)

app = Agnara("shop")


@app.capability(description="Read one order.")
def show(order_id: str, verbose: bool = False) -> dict[str, Any]:
    return {"id": order_id, "verbose": verbose}


@app.capability(description="Create an order.")
def create(order: dict[str, Any], ledger: Ledger) -> dict[str, Any]:
    return {"sku": order["sku"], "note": ledger.record(str(order["sku"]))}


http = Http("public")
http.get(
    "/orders/{order_id}",
    show,
    Binding("order_id", BindingSource.PATH),
    Binding("verbose", BindingSource.QUERY),
    openapi=OpenApiOperation(summary="Show an order", publish_description=True),
)
http.post(
    "/orders",
    create,
    Binding("order", BindingSource.BODY),
    openapi=OpenApiOperation(summary="Create an order"),
)

asgi = http.compile(
    app.compile(),
    dependencies=dependencies,
    openapi=OpenApiInfo("Shop API", "2026.1"),
    documentation=HttpDocumentation(),
)
```

`asgi` is an ASGI 3 application. Hand it to any ASGI server:

```bash
uvicorn app:asgi
```

Agnara speaks ASGI 3. The framework-neutral embedding contract is ADR 0094;
version-pinned host fixtures validate selected FastAPI, Django, Starlette and
Litestar compositions. `docs/INTEROPERABILITY.md` states their exact scope.

## Who owns what

The lifecycle is the application's, and there is no hidden global state. Two
`Http` builders in one process share nothing.

| Step | Owner | Call |
| --- | --- | --- |
| Create the application | you | `Agnara("shop")` |
| Declare capabilities | you | `@app.capability` |
| Freeze capabilities | you | `app.compile()` |
| Declare routes | you | `http.get(...)`, `http.post(...)` |
| Compile and freeze the surface | you | `http.compile(...)` |
| Startup and shutdown | you, through `lifecycle` | ASGI `lifespan` |
| Serve a request | the ASGI server | `asgi(scope, receive, send)` |

`http.compile()` is the startup step. Routes are parsed, collisions detected,
capabilities resolved, execution plans compiled and bindings validated, and the
result frozen (ADR 0005). A request then costs a trie lookup, a binding pass,
one invocation and one serialization.

The builder is single-use: after `compile()`, a further `http.get(...)` raises
rather than being silently dropped.

### Startup and shutdown

```python
from contextlib import asynccontextmanager


@asynccontextmanager
async def lifecycle():
    pool = await open_pool()
    try:
        yield
    finally:
        await pool.close()


asgi = http.compile(app.compile(), dependencies=dependencies, lifecycle=lifecycle)
```

Startup enters the context manager, shutdown exits it. It cannot hand a value
back on purpose: application state belongs in dependency providers, which every
transport can reach, rather than in something only HTTP knows about.

The HTTP surface owns its DI container. ASGI lifespan shutdown closes singleton
provider resources before exiting the application lifecycle. Lifespan also runs
without a callback, so dependency cleanup does not require a custom hook. Keep
lifespan enabled on the ASGI server; requests must be drained before shutdown.
Each compiled surface belongs to one worker event loop.

The [runnable HTTP example](../examples/http_service.py) shows a server-free
host: one `asyncio.run` owns startup, every request and shutdown, and a task
group joins the lifespan task. Its fresh-application factory keeps repeated
demonstrations independent of the module-level `asgi` entry point. The local
`lifespan` and `request` helpers demonstrate ASGI messages; they are example
code, not framework APIs or a production server. Its
[lifecycle tests](../tests/docs/test_http_service_example.py) verify singleton
cleanup on success, host failure and cancellation.

## Bindings are explicit

Agnara does not infer that `{order_id}` in a path fills an input called
`order_id` (ADR 0026). Renaming a capability parameter should fail at startup,
not become a confusing validation error on the first request:

```
HttpDefinitionError: required input 'order_id' has no HTTP binding
```

`wire_name` renames an input on the wire, so a capability stays unaware that
HTTP exists:

```python
http.get("/me", show, Binding("account_id", BindingSource.HEADER, wire_name="x-account-id"))
```

Supported JSON body annotations today are standard-library dataclasses,
`dict[str, T]`, `list[T]`, primitives, tuples, unions, `Literal` and `Enum`.
Dataclasses are materialized recursively at this HTTP boundary before the
shared strict validation path runs (ADR 0075).

## Cookies, forms and uploads

ADR 0072 fixes what the baseline owns of the request surface. Three sources join
the four above, and they are the difference between "serves JSON" and "serves
an ordinary web application".

### A session cookie

```python
http.get("/profile", profile, Binding("session", BindingSource.COOKIE, wire_name="sid"))
```

One RFC 6265 pair, read by name, validated like any other scalar. Cookie names
are **case-sensitive**, unlike headers. A value is opaque text: percent,
base64 and quoted forms arrive exactly as sent, because guessing an encoding
would corrupt a value your capability is about to validate.

A cookie pair your application never set, whose name is not an HTTP token, is
skipped rather than failing the request. A repeated cookie *is* refused, like
any repeated scalar.

Sessions are yours: a cookie binding plus your own store. Agnara ships no
session framework.

### An HTML form

```python
http.post(
    "/sessions",
    sign_in,
    Binding("email", BindingSource.FORM),
    Binding("password", BindingSource.FORM),
    Binding("remember", BindingSource.FORM),
)
```

One declaration reads **both** `application/x-www-form-urlencoded` and
`multipart/form-data`, because you asked for a field and an HTML form picks
the encoding from its `enctype`. Fields are scalars and are type-checked;
`+` decodes to a space; a repeated field is refused.

### A file upload

```python
http.post(
    "/avatar",
    store,
    Binding("caption", BindingSource.FORM),
    Binding("avatar", BindingSource.UPLOAD, wire_name="file"),
    max_body_bytes=4 * 1024 * 1024,
    max_parts=8,
)


@app.capability
def store(caption: str, avatar: bytes) -> dict[str, Any]: ...
```

An upload binds to **`bytes`**, and the input must be annotated `bytes` — the
compiler refuses anything else, because decoding arbitrary uploaded bytes as
text fails on the first PNG.

What you should know before using it:

- **It is buffered in memory**, bounded by `max_body_bytes` (1 MiB by
  default). A route that raises the limit to 100 MB will hold 100 MB per
  concurrent request. That is your decision; request bodies are not streamed.
- **Nothing touches the filesystem.** There is no temporary file, so there is
  nothing to leak and nothing to clean up on cancellation or error. The bytes
  are owned by the invocation and released with it.
- **The client filename is not exposed.** It is attacker-controlled, and every
  safe use of it generates a name anyway. If you need an extension, ask for it
  as a form field. Exposing a filename needs the upload value type ADR 0072
  defers.
- **`max_parts` bounds the part count** (64 by default), separately from
  total size, because a small body can still carry thousands of empty parts.
- **One file per part name.** Several files need the collection binding
  ADR 0026 deferred.

### One request has one body

`BODY`, `FORM` and `UPLOAD` all read the request body. Combining `BODY` with
either of the others is refused at compile time — one request has one body and
the adapter will not guess. `FORM` and `UPLOAD` combine freely, which is what
an upload form posts.

A route with an upload accepts `multipart/form-data` only; a route with fields
alone accepts either encoding. The OpenAPI document advertises exactly that.

## Streaming with server-sent events

The [runnable SSE guide](#sse-example) demonstrates completion, pre-output
failures, late failures, scope denial and disconnect cleanup without a server.

A capability declared `streaming=True` yields units instead of returning one
value, so it has no complete JSON representation and an ordinary `get` refuses
it. `Http.sse` projects the stream over HTTP (ADR 0085):

```python
from collections.abc import AsyncIterator

from agnara import Agnara
from agnara_http import Binding, BindingSource, Http

app = Agnara("reports")


@app.capability(streaming=True, output=dict[str, int])
async def rows(report_id: int) -> AsyncIterator[dict[str, int]]:
    for line in range(report_id, report_id + 3):
        yield {"line": line}


http = Http()
http.sse("/reports/{report_id}", rows, Binding("report_id", BindingSource.PATH))
asgi = http.compile(app.compile())
```

A browser reads it with no Agnara vocabulary at all, because each unit is a
standard unnamed `message` event carrying one compact JSON value:

```text
200
content-type: text/event-stream; charset=utf-8
cache-control: no-store

data: {"line":7}

data: {"line":8}

data: {"line":9}

event: agnara.terminal
data: {"outcome":"completed","units":3}
```

**The response starts late, on purpose.** Policy, binding, validation,
dependency construction and the *first* pull all happen before the `200`. A
failure there has exposed nothing, so it is still an ordinary RFC 9457 problem
response with the status the table above gives it — a denied policy is `403`,
an expired deadline is `504`, a raised handler is a redacted `500`. An empty
producer is a success, not a failure: the response starts and ends with
`units: 0`.

**The end is stated, not inferred.** A closed connection cannot tell
exhaustion from failure, so every started response ends with one
`agnara.terminal` event. `outcome` is the core `StreamTerminal` value and
`units` is exactly how many data events were sent. A failure *after* output
adds a `problem` member carrying the same redacted problem document the
complete boundary would have produced:

```text
data: {"line":7}

event: agnara.terminal
data: {"outcome":"interrupted","problem":{...,"status":500},"units":1}
```

That is the whole point of the terminal event: a client that received one row
is never told the invocation produced nothing.

**Demand is the client's.** One pull, one encode, one awaited send, in that
order. A slow reader slows the producer, and the adapter holds at most one
encoded event — there is no queue anywhere. When the peer disconnects, the
producer is cancelled and its `finally` runs before the request returns; no
terminal event is promised to a connection that has gone.

What an SSE route deliberately does not do:

- **No request body.** `BODY`, `FORM` and `UPLOAD` bindings are refused: a
  browser `EventSource` issues a `GET`, and this projection supplies no
  request-body streaming contract. Path, query, header and cookie all work.
- **No `HEAD`.** It answers `405`, and `Allow` says `GET` only. Consuming a
  one-shot producer to discard every unit is not a useful answer.
- **No OpenAPI operation.** `sse` takes no `OpenApiOperation` and the route is
  absent from the document. There is no reviewed response schema for arbitrary
  stream units or for the terminal event, and inventing one would be a promise
  nobody reviewed (ADR 0085 D6).
- **No replay.** No `id` or `retry` field is sent and `Last-Event-ID` carries
  no meaning. A reconnecting client starts a new, ordinary invocation, with
  every policy and effect rule applied again.

`max_event_bytes` bounds one encoded event and defaults to the 1 MiB used for
request bodies. A larger unit fails the response rather than being truncated:
the operator gets a diagnostic naming the size, never the value.

This is deliberately the adapter's only per-unit resource limit. Connection
admission, concurrent connection counts, idle/read/write timeouts, TLS,
reverse-proxy buffering and process memory ceilings belong to the ASGI server
or reverse proxy that owns those resources. Configure them there; neither the
kernel nor `Http.sse` fabricates server policy.

### SSE example

From the repository root with Python 3.14:

```bash
uv sync
uv run python examples/http_sse.py
```

The complete [example](../examples/http_sse.py) uses only governed public
imports and needs no server or external service. It drives the compiled ASGI
application with an in-memory peer and prints:

```text
completed: status=200 units=2 outcome=completed closed=1
denied: status=403 units=0 outcome=forbidden closed=0
invalid_input: status=400 units=0 outcome=invalid_input closed=0
first_failure: status=500 units=0 outcome=internal_failure closed=1
late_failure: status=200 units=1 outcome=interrupted closed=1
disconnect: status=200 units=1 outcome=disconnected closed=1
```

`closed` counts invocation-provider teardown. Zero on the denied and invalid
paths means the resource was never opened. It does not mean a resource leaked.

#### Compose the SSE example

The `rows` capability is an async generator with `streaming=True` and an
explicit `output=dict[str, int]`. The runtime validates every yielded unit
against that output contract; its return annotation alone would not declare
the contract.

Every actual yielded value must satisfy the unit schema. Yielding `Success`
or `Failure` does not create a complete-result envelope: these objects are
data and receive the same unit validation. A rejected first unit produces a
redacted problem response; after valid output, rejection preserves that output
and ends with an interrupted terminal event and the valid-unit count.

The `count` input has an explicit query binding:

```python
from agnara_http import Binding, BindingSource, Http

http = Http("public")
http.sse("/rows", rows, Binding("count", BindingSource.QUERY), max_event_bytes=1024)
asgi = http.compile(app.compile(), dependencies=dependencies, request_timeout=2)
```

This is a composition excerpt from the example. `app`, `rows` and
`dependencies` are explicitly defined there. The invocation-scoped async
generator provider opens `ReportSession` and closes it in `finally`.
The handler receives that domain resource by type, with no HTTP request object.

The application compiles once before serving. The example owns ASGI startup,
the request and shutdown on the same event loop; a task group joins its
lifespan task. Request and demonstration timeouts bound execution. A real ASGI
server owns these messages and must keep lifespan enabled and drain requests
before shutdown.

#### Read success and failure

For the two-unit success, the wire body is:

```text
data: {"line":0}

data: {"line":1}

event: agnara.terminal
data: {"outcome":"completed","units":2}

```

The response uses `text/event-stream; charset=utf-8` and `cache-control:
no-store`. The response starts only after the first unit can be delivered.
An empty stream still returns `200` and a `completed` terminal with zero units.

The deliberately failing producer uses a synthetic diagnostic to demonstrate
redaction. If it raises before the first unit, the caller receives an ordinary
`500` RFC 9457 problem with `internal_failure`. If it raises after one unit,
HTTP has already started with `200`; the single `agnara.terminal` event instead
carries `outcome: interrupted`, `units: 1` and the redacted problem. Neither
response contains the diagnostic. The client must inspect the terminal outcome
even when the HTTP status was successful.

The producer closes before the invocation provider on success and both failure
paths. Output delivery does not transfer resource ownership to the caller.

#### Authorization and invalid input

The shipped HTTP capability boundary invokes as the anonymous principal. This
example does not authenticate a caller or map headers into authority. Its
`protected` capability requires `reports:read`, so the scope policy returns
`403` before constructing `ReportSession` or entering the protected handler.

A non-integer `count` query produces `400 invalid_input` before resource and
handler work. Neither case starts an SSE response or emits a terminal event.
If an authenticated application needs to invoke capabilities through a host,
use the explicit [embedding contract](INTEROPERABILITY.md); this guide adds no
HTTP authentication bridge. Authorization remains independent of discovery.

#### Disconnect and limits

The in-memory peer sends `http.disconnect` after receiving the first data
event. The producer then waits for demand; the adapter's owned watcher cancels
it, closes its generator and dependency, and joins its work before returning.
There is no terminal event to a disconnected peer. A connection close without
a terminal must not be interpreted as completed delivery.

The example collects a bounded response for inspection. That collector is not
a network client: a real client must parse SSE incrementally across arbitrary
byte chunks. The adapter itself pulls one unit per completed send without a
prefetch queue. The regression tests also verify that no task survives a case.

## WebSocket streaming (experimental)

The [runnable WebSocket guide](#websocket-example) demonstrates completion,
fail-closed `Origin` rejection, pre-accept refusal, redacted interruption and
disconnect cancellation.

`Http.websocket` projects one `streaming=True` capability over an ASGI 3.0
`websocket` scope (ADR 0104):

```python
http.websocket(
    "/events/{topic}",
    events,
    Binding("topic", BindingSource.PATH),
    allowed_origins=["https://app.example.com"],
)
```

`allowed_origins` is required and fail-closed: empty sets, wildcards (`*`) and
invalid origins are rejected at compile time, and requests without a single
matching `Origin` header close with `1008` before `websocket.accept` or DI
activation. Only handshake-bound inputs (`PATH`, `QUERY`, `HEADER`, `COOKIE`)
are permitted; `BODY`, `FORM`, `UPLOAD` and `OpenApiOperation` are rejected at
compile time, and WebSocket routes are excluded from OpenAPI. The first stream
unit is pulled before `websocket.accept`, outbound frames are finite UTF-8 JSON
(`unit`, `terminal`, `interrupted`) bounded by `max_frame_bytes` (default
`65_536`), and client disconnect or unexpected inbound frames cancel the owned
producer.

### WebSocket example

From the repository root with Python 3.14:

```bash
uv sync
uv run python examples/http_websocket.py
```

The complete [example](../examples/http_websocket.py) uses only governed public
imports and needs no server or external service. It drives the compiled ASGI
application with an in-memory peer and prints:

```text
completed: accepted=True units=2 close=1000 outcome=completed closed=1
untrusted_origin: accepted=False units=0 close=1008 outcome=rejected closed=0
denied: accepted=False units=0 close=1008 outcome=rejected closed=0
invalid_input: accepted=False units=0 close=1008 outcome=rejected closed=0
first_failure: accepted=False units=0 close=1011 outcome=rejected closed=1
late_failure: accepted=True units=1 close=1011 outcome=interrupted closed=1
disconnect: accepted=True units=1 close=None outcome=disconnected closed=1
```

`closed` counts invocation-provider teardown. Zero on the untrusted-origin,
denied and invalid paths means the resource was never opened; it does not mean
a resource leaked.

#### Compose the WebSocket example

The `rows` capability is an async generator with `streaming=True` and an
explicit `output=dict[str, int]`. The runtime validates every yielded unit
against that output contract before encoding a WebSocket text frame.

The `count` input has an explicit query binding:

```python
from agnara_http import Binding, BindingSource, Http

http = Http("public")
http.websocket(
    "/ws/rows",
    rows,
    Binding("count", BindingSource.QUERY),
    allowed_origins=["https://app.example.com"],
    max_frame_bytes=1024,
)
asgi = http.compile(app.compile(), dependencies=dependencies, request_timeout=2)
```

This is a composition excerpt from the example. `app`, `rows` and
`dependencies` are explicitly defined there.

#### Read success, refusal and failure

Before calling `websocket.accept`, the adapter verifies:

1. a single exact-match `Origin` header from `allowed_origins`;
2. policy and authorization checks;
3. handshake input binding and validation;
4. the first stream pull (or empty-stream completion) and frame encoding.

If `Origin`, policy or input checks fail, the adapter closes with `1008`
before `websocket.accept` and without opening DI resources. If the first pull
fails before output, it closes with `1011` (or `1008` for non-internal
failures) before `websocket.accept`.

For a two-unit success, the outbound text frames are:

```json
{"data":{"line":0},"type":"unit"}
{"data":{"line":1},"type":"unit"}
{"outcome":"completed","type":"terminal","units":2}
```

Followed by `websocket.close(1000)`. If a producer fails after yielding one
unit, the adapter sends a redacted `interrupted` frame (`outcome: "interrupted"`,
`units: 1`, `error: {"code": "internal_failure", ...}`) and closes with `1011`.
Raw exception strings such as `demo-private-diagnostic` never cross the wire.

#### Backpressure, disconnect and limits

Delivery is pull-coupled: the adapter sends one unit before pulling the next,
so a slow consumer applies backpressure directly to the producer. A background
receiver watches `websocket.receive` for `websocket.disconnect` or unexpected
inbound client frames; either cancels the producer immediately (closing with
`1008` on unexpected client frames) and awaits same-loop DI teardown.

`max_frame_bytes` defaults to `65_536` bytes. Subprotocol negotiation
(`subprotocol=None`), bidirectional RPC and OpenAPI projection are unsupported.

## OpenAPI

`OpenApiInfo` supplies document metadata; `OpenApiOperation` on a route is the
decision to publish that operation at all.

```python
document = asgi.openapi()   # a dict, deterministic for one compiled surface
```

An exposure declared without an `OpenApiOperation` is served and appears
nowhere in the document — no path, no identifier, no description, no tag, no
schema fragment (ADR 0035). Publication is opt-in so that a deployment which
has not decided what to publish publishes nothing.

### Complete-result output schemas

For a published operation with a response body, the 200 `application/json`
schema comes from the same compiled `output=...` contract the runtime validates.
Declare it once on the capability; a handler return annotation alone does not
create an output contract. Omitted or explicit `Any` remains unconstrained.
[ADR 0097](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0097-http-openapi-output-schemas.md) records the HTTP projection.

The existing 200/204/default status vocabulary is unchanged. Non-None successes
serialize as JSON 200; None still becomes a bodyless 204. The schema is copied
without interpreting nullable/custom fragments to infer reachable statuses:
a nullable or null-only output contract does not cause a JSON null response.
HEAD has no response content and does not retrieve output schema metadata.
SSE operations remain absent from OpenAPI.

Unpublished operations are filtered before output metadata is read. Published
output fragments pass the same defensive JSON copy/validation as inputs;
invalid metadata fails when OpenAPI is projected, including startup when a
schema/documentation surface is configured. The projected document and served
bytes retain no mutable alias to the schema-port fragment. Publishing a schema
does not grant invocation authority or execute a handler/provider.

`HttpDocumentation()` is the supported local documentation profile. It serves
the generated canonical OpenAPI 3.2 document at `/openapi.json` and local,
hash-verified Swagger UI at `/docs`; no CDN, separate ASGI app or
application-authored HTML is needed. `try_it` is disabled and authorization is
not persisted by default.

```python
from agnara_http import DocumentationAssets, HttpDocumentation, Scalar, SwaggerUI

# A different Swagger route, explicit request controls, and a supported
# alternative UI. Each selected UI owns its own route and try-it setting.
documentation = HttpDocumentation(
    swagger=SwaggerUI(path="/reference", try_it=True),
    scalar=Scalar(path="/scalar"),
)

# Schema-only publication:
schema_only = HttpDocumentation(swagger=None)

# HTML without a published schema: the UI receives the generated document
# directly and `/openapi.json` is absent.
embedded = HttpDocumentation(schema=None)

# CDN delivery is explicit and grants exactly this built-in provider origin.
cdn = HttpDocumentation(
    swagger=SwaggerUI(assets=DocumentationAssets.remote("https://unpkg.com"))
)
```

`ReDoc()` is available as a selection but currently refuses Agnara's canonical
OpenAPI 3.2 document at compile time because the pinned ReDoc 2.5.3 release
declares only 3.1 support. Agnara never downgrades the generated document to
make a viewer render. The extension protocol for third-party providers remains
internal for 1.0.

The selected page, schema and every local asset reserve routes through the same
startup collision boundary as capabilities. They support exact `GET`/`HEAD`
request methods and return 405 with `Allow: GET, HEAD` otherwise. This also
applies to Explorer and viewer-specific discovery; lowercase or malformed
method tokens never publish their content. Under an ASGI mount (`root_path="/api"`)
the page and initializer use `/api/...` URLs automatically.

## Explorer

Explorer is not an OpenAPI UI. It renders a filtered protocol-neutral snapshot
and requires the application to provide the visibility policy and identity
resolver explicitly:

```python
from agnara import Principal
from agnara.introspection import DiscoveryVisibility, ScopeVisible, snapshot
from agnara_http import HttpExplorer

explorer = HttpExplorer(
    snapshot=snapshot([], project="shop"),
    visibility=DiscoveryVisibility.unrestricted(ScopeVisible()),
    principals=lambda scope: Principal("operator"),
    challenge="Bearer",
)
asgi = http.compile(app.compile(), explorer=explorer)
```

Supply the original unfiltered snapshot. The current checkout rejects an
already filtered source at startup. Explorer filters for each viewer and
names the withheld groups on partial pages. It omits safety and transport
claims when those facts are unavailable. See the
[version 2 discovery contract](CLI_SPEC.md#reading-snapshot-version-2).

Viewing an operation grants no permission to invoke it.
The JSON discovery endpoint and third-party documentation providers
remain internal. `openapi_path` remains the legacy schema-only spelling and
cannot be combined with `documentation`.

Explorer pages are viewer-specific. Their default `Cache-Control` is
`private, no-store`. A custom `cache_control` must include an unqualified
`private` or `no-store` directive; `max-age` alone, field-qualified
`private="..."`, and `must-understand` cannot protect the whole page from
shared caches. `private, max-age=60` remains available for browser-local
caching. Keep the default `no-store` when a browser might switch identities,
such as through cookies, because its local cache can outlive that switch.

The request surface projects truthfully. A cookie is `in: cookie`. Form fields
and uploads are properties of one `requestBody` object with
`additionalProperties: false` — they are a body, not parameters — an upload is
`{"type": "string", "format": "binary"}`, and `encoding` carries the part's
content type as RFC 7578 requires. The advertised media types are the ones the
route accepts and no others.

`publish_description` is separate from `summary` because a capability docstring
is written for developers reading the code and may say more than a public
document should.

## Failures

Capability failures become RFC 9457 problem documents with
`content-type: application/problem+json`. The `code` member is the stable
machine-readable discriminator.

| Situation | Status | `code` |
| --- | --- | --- |
| No route matches | 404 | `not_found` |
| Route matches, method does not | 405 | — (`Allow` header) |
| Query, header or body cannot be decoded | 400 | `invalid_input` (`details.location`) |
| Value fails its compiled schema | 400 | `invalid_input` (`details.path`) |
| Body exceeds the limit | 413 | `content_too_large` |
| Multipart carries more than `max_parts` | 413 | `content_too_large` |
| Malformed multipart body or part | 400 | `invalid_input` |
| Form field is not valid UTF-8 | 400 | `invalid_input` (`details.location`) |
| A policy denies the invocation | 403 | `forbidden` |
| Deadline exceeded | 504 | `timeout` |
| Handler raised | 500 | `internal_failure` (message redacted) |

A request method is matched exactly. RFC 9110 section 9.1 makes the method
token case-sensitive, so `post` is not `POST` and reaches no route registered
under the latter. Authoring stays forgiving in the other direction:
`http.post(...)` and an explicit `"POST"` register one route, because case
folding belongs to declaration rather than to dispatch. A request method
outside the RFC 9110 token grammar is unroutable, answered like any other
unmatched target rather than raised.

The built-in scope policy returns `required scopes not granted` for a missing
grant. It does not include scope labels in HTTP or MCP errors. Operators can
enable the `agnara.policy.scopes` DEBUG logger to see escaped missing labels
and the capability identifier; other policy messages remain caller-facing.

Decoded JSON is materialized after policy and before strict validation. This
is why a nested dataclass error uses canonical `details.path` beginning with
the capability input name rather than transport `details.location`. Direct
Python invocation remains strict. See the [shared adapter contract](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0077-cross-surface-schema-policy-and-failure-consistency.md)
and its [conformance tests](../tests/conformance/test_schema_policy_failure_consistency.py).

Baseline capability dispatch has no HTTP authentication bridge and runs as
anonymous. Because declared scopes compile into the common plan, a scoped HTTP
capability fails closed with `403`; discovery visibility is not authorization.

`type` is `about:blank` unless you pass `problem_base_uri`, because Agnara does
not invent a documentation origin for your errors.

### Composition mistakes

`HttpDefinitionError` covers a duplicate route, an input with no binding or an
unsupported one, a declaration after compilation, and a surface that cannot be
projected into OpenAPI truthfully. It subclasses `DefinitionError`, so
`except AgnaraError` already covers it, and the adapter's own diagnostic stays
on `__cause__`.

A capability that is not declared on the registry you pass to `compile()`
raises `DefinitionError` unchanged: that is a capability mistake, not an HTTP
one.

## Composing with other transports

`HttpApplication.exposures` contributes to the project-wide exposure registry,
so one capability reachable over HTTP and MCP has one answer to "where is this
reachable?" (ADR 0070):

```python
from agnara.exposure import compile_exposures
from agnara.introspection import describe_app, snapshot

capabilities = app.compile()
asgi = http.compile(capabilities, dependencies=dependencies)
exposures = compile_exposures(capabilities, [asgi.exposures, mcp.compile_surface()])

document = snapshot([describe_app(app, asgi.plans, exposures=exposures)])
```

`asgi.plans` carries one compiled plan per capability *this surface exposes*,
so you need not compile them again. `describe_app` wants a plan for every
declared capability, so an application with capabilities HTTP does not expose
must compile those itself and pass the combined set.

## Baseline limitations

Stated plainly, because a guide that omits its limits is how a framework earns
distrust.

**Kept internal deliberately.** The third-party documentation-provider
extension protocol and the authorized introspection **discovery** endpoint are
not public composition APIs. Built-in Swagger UI, Scalar, ReDoc selection and
the read-only Agnara **Explorer** are supported through the typed values above.

**Not implemented, and where to put it instead.** ADR 0072 classifies every
deferred request feature rather than leaving it implicit.

| Deferred | Why, and what to do in the baseline |
| --- | --- |
| Multiple files, repeated form fields | Both need a collection binding, which ADR 0026 deferred deliberately and which decides how a list arrives through *every* transport. Use distinct part names. |
| Client filename, per-part content type | Both need a public upload value type, and that is a core-visible schema shape MCP and introspection project too. Ask for a filename as a form field if you need one. |
| Streaming request bodies, large uploads | Not part of the current request contract. An upload remains bounded `bytes`; a future input-streaming design needs its own cross-surface decision. |
| SSE replay and `Last-Event-ID` | Replay requires a separate contract. Use `Http.sse` for live streaming responses. |
| CORS, compression, trusted hosts, proxy header trust | Put them in the reverse proxy or ASGI server in front of the application, or wrap the `HttpApplication` in any third-party ASGI middleware — it is an ASGI 3 callable, so they compose. |
| Static files | A web server or CDN. Agnara serves capabilities. |
| Middleware / interceptor hook | Wrap the compiled application at the ASGI layer to keep transport objects out of capability handlers. See [ADR 0072](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0072-http-request-surface-scope.md). |
| Sessions | A cookie binding plus your own store. |
| Content negotiation, conditional and range requests | A response-model question, not a request one. Needs an RFC. |

**Dataclass bodies.** A JSON object bound to a standard-library dataclass is
materialized recursively before core validation, including nested dataclasses,
lists, dictionaries, tuples, unions and JSON-valued enums. Unknown fields and
missing required fields fail at the HTTP boundary. Direct core invocation
remains strict: only the transport that knows it received JSON performs this
conversion (ADR 0075, [issue #296](https://github.com/Blandskron/agnara/issues/296)).

**No authentication.** Every HTTP invocation runs as the anonymous principal,
so a capability carrying a `ScopePolicy` always answers `403`. Nothing here can
produce a `401`. To serve authenticated callers, use the
[embedding guide](EMBEDDING.md): the host verifies identity and calls the
runtime. The [roadmap](../ROADMAP.md) schedules a native identity contract.

**Distribution.** `agnara-http` is part of the synchronized published
seven-distribution set. Install the exact target version alongside the kernel;
see the [release guide](releases/README.md) for current publication state.

**Compatibility promise.** Every supported name here is `stable`. The 1.x
contract preserves those names; `docs/PUBLIC_API.md` records the policy and ADR
0095 requires a changelog entry and migration guidance for a future break. The
`Http.websocket` method is the exception: it is experimental and may change in a
minor release.
