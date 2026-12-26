# ADR 0104 — Initial WebSocket streaming projection

- Status: Accepted
- Date: 2026-12-01
- Tracking: GitHub Issue #821 (WS-02), #823 (WS-03)
- Initiative: Protocol Projections
- Answers: RFC 0013 Q1–Q9
- Related: ADR 0026, ADR 0029, ADR 0041, ADR 0045, ADR 0046, ADR 0070, ADR 0071, ADR 0072, ADR 0084, ADR 0085, ADR 0086, ADR 0087, ADR 0091, RFC 0009, RFC 0013

## Context

[RFC 0013](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/rfc/0013-websocket-streaming-projection.md) framed nine
architectural questions (Q1–Q9) for projecting ADR 0084/0086 streaming
capabilities (`open_stream`) over ASGI 3.0 WebSockets while preserving core
neutrality, pre-output authority, explicit stream ownership, bounded pull
demand, cancellation propagation and OpenAPI separation.

[WS-01](../../experiments/websocket/README.md) (`experiments/websocket/`,
retained evidence in `experiments/websocket/observed-windows.json` on
CPython 3.14.4, `surviving_tasks: 0`) tested both in-process ASGI 3.0 and an
RFC 6455 TCP loopback harness (`127.0.0.1:0`) using only Python's standard
library and canonical public `agnara` exports. It demonstrated:

- Missing or untrusted `Origin` headers can be rejected before
  `websocket.accept` (`1008` in ASGI, HTTP `403` on TCP loopback) with zero DI
  providers opened.
- Option A (`handshake` bindings + pre-accept first pull) rejects policy,
  input and first-pull failures before switching protocols, whereas Option B
  (`initial_frame`) must accept the socket first and signal input or policy
  denials through post-accept frames and close codes.
- Pre-output and post-output unexpected exceptions can be redacted uniformly
  to `{"code": "internal_failure", "message": "capability invocation failed"}`
  with RFC 6455 close code `1011`, and oversized outbound units can be refused
  without truncation.
- Coupling `await stream.__anext__()` directly to `await send(...)` enforces
  zero-prefetch pull backpressure, while a structured `websocket.receive`
  watcher cancels a suspended producer on `websocket.disconnect` or abrupt TCP
  drop and completes same-loop `Scope.INVOCATION` teardown without disturbing
  shared `Scope.SINGLETON` resources.

This ADR proposes the initial bounded WebSocket projection contract for
maintainer review. It adds no runtime code, no ASGI `websocket` handler, no
public `agnara_http` export and no maturity promotion; `docs/MATURITY.md`
remains `WebSockets | PLANNED` until this decision is accepted and implemented.

## Proposed decision

### D1 — Placement and explicit exposure API (answers Q1)

WebSocket streaming lives in `agnara-http` as an explicit exposure method on
`Http` (`Http.websocket(path, capability, *bindings, ...)`), reusing the
existing ASGI 3.0 `HttpApplication`, `lifespan` container ownership
(ADR 0029), compiled path routing and principal extraction boundary rather than
introducing a separate eighth distribution.

Compilation enforces all of the following:

- the target capability's compiled plan MUST have `streaming=True`;
  complete-result plans are rejected at compile time (mirroring `Http.sse` in
  ADR 0085 D1);
- ordinary HTTP route declarations (`get`, `post`, `put`, `patch`, `delete`,
  `route`, `sse`) continue to reject `websocket` scope traffic and cannot
  implicitly upgrade to WebSockets;
- `OpenApiOperation` metadata is rejected at compile time; and
- `agnara-core` imports no WebSocket or ASGI concepts, close codes, frame
  types or subprotocol types.

The ASGI boundary in `agnara-http` adds `websocket` scope dispatch alongside
`http` and `lifespan` only when the compiled application registers at least one
WebSocket exposure; unmatched `websocket` paths close pre-accept with `1008`.

### D2 — Handshake security and fail-closed `Origin` policy (answers Q2)

Browsers attach ambient credentials (such as cookies) to WebSocket upgrades
without CORS preflight enforcement. Every `Http.websocket` exposure therefore
requires an explicit, non-empty `allowed_origins` collection of exact
`scheme://host[:port]` strings (normalized ASCII origin values):

- Omitting `allowed_origins`, passing an empty collection, or including a
  wildcard (`"*"`) is a compile-time `DefinitionError`.
- On `websocket.connect`, before authentication side effects or
  `websocket.accept`, the adapter checks the handshake `Origin` header for an
  exact case-normalized match against `allowed_origins`.
- A missing, malformed or untrusted `Origin` closes pre-accept with
  `websocket.close(code=1008)` (causing the ASGI server to reject the HTTP
  upgrade with `403`, as observed in WS-01) without opening DI providers or
  invoking the capability.

Authentication remains strictly host-owned at the handshake boundary: the host
authenticator resolves a `Principal` before `websocket.accept` (defaulting to
`AnonymousPrincipal` when unauthenticated). Raw tokens, cookies or session
objects never enter the kernel, and documentation must advise against passing
bearer secrets in query strings.

### D3 — Initial input binding model: handshake-bound Option A (answers Q3)

The initial WebSocket projection adopts **Option A (handshake-bound server
stream)**, matching `Http.sse` (ADR 0085 D1):

- Allowed binding sources are `PATH`, `QUERY`, `HEADER` and `COOKIE`.
- `BODY`, `FORM` and `UPLOAD` bindings are rejected at compile time, and
  repeated values/collections follow ADR 0072 refusal rules.
- After `Origin` verification and principal resolution, the adapter binds
  inputs, constructs `ExecutionContext`, enters
  `open_stream(..., input_materializer=materialize_json)` and pulls and
  encodes the first unit (or observes clean empty exhaustion) **before**
  calling `websocket.accept`.

Choosing Option A for the first slice preserves pre-accept refusal for
authentication, policy, schema validation and first-pull failures without
introducing a post-accept inbound request-frame state machine. **Option B**
(accepting one bounded initial JSON request frame for structured payloads) is
explicitly deferred as a future additive mode requiring its own follow-up
decision.

### D4 — Wire frame schema, size limits and RFC 6455 close codes (answers Q4)

All outbound application messages are UTF-8 JSON text frames
(`websocket.send({"type": "websocket.send", "text": ...})`) serialized with
strict finite JSON rules (`allow_nan=False`, rejecting unpaired Unicode
surrogates and non-finite floats):

- **Data unit:**
  `{"type":"unit","data":<serialized JSON value>}`
- **Normal completion (including empty stream):**
  `{"type":"terminal","outcome":"completed","units":<int>}` followed by
  `websocket.close(code=1000)`
- **Post-output interruption (`StreamInterrupted`, deadline or late encoding/size failure):**
  `{"type":"interrupted","outcome":"interrupted"|"timed_out","units":<int>,"error":{"code":<canonical code>,"message":<redacted message>}}`
  followed by `websocket.close(code=1011)` (or `1008` for policy/client-class
  canonical codes)

Failure mapping and redaction rules:

- **Pre-output / pre-accept failures** (origin, auth, policy, invalid input,
  or first-pull failure before `websocket.accept`) close pre-accept with no
  application frames:
  - `1008` (Policy Violation) for `invalid_input`, `unauthenticated`,
    `forbidden`, `interaction_required`, `not_found`, `conflict` and
    `rate_limited`;
  - `1011` (Internal Error) for `internal_failure`, `unavailable` and
    `timeout`.
- **Redaction:** `FailureCode.INTERNAL_FAILURE` always emits
  `{"code":"internal_failure","message":"capability invocation failed"}` and
  never discloses raw exception text, tracebacks, dependency values or request
  fragments.
- **Frame size budget:** each exposure owns a positive `max_frame_bytes`
  ceiling, defaulting to `65_536` bytes (64 KiB) measured on the UTF-8 encoded
  text frame before `websocket.send`. An oversized unit is never truncated or
  logged by value; before `accept` it closes pre-accept with `1011`, and after
  `accept` it emits a redacted `interrupted` frame if writable, closes with
  `1011` and closes the owned stream.

### D5 — Structured disconnect monitoring and pull-demand ownership (answers Q5)

Once `websocket.accept` succeeds, the adapter owns exactly two sibling tasks
under structured concurrency (`asyncio.TaskGroup`) for the lifetime of the
connection:

1. **Stream pump:** repeats strictly in order — `await stream.__anext__()`,
   encode one frame within `max_frame_bytes`, `await send(...)`. The next pull
   never starts until `send(...)` returns, guaranteeing zero prefetch and no
   unbounded send buffer.
2. **Receive watcher:** awaits `websocket.receive()`. On
   `websocket.disconnect`, it cancels the pump task immediately so
   `CancelledError` propagates into a suspended producer and runs same-loop
   `Scope.INVOCATION` teardown. Because this projection is unidirectional, any
   unexpected client data frame (`websocket.receive` with `text` or `bytes`)
   is treated as a protocol violation: the watcher cancels the pump, closes
   with `1008` if writable, and tears down the stream.

Both tasks are cancelled and joined before the ASGI callable returns, leaving
zero surviving background tasks (`surviving_tasks == 0`). An `OSError` from
`send(...)` is treated as peer disconnect rather than a server error.
Application/server cancellation propagates unchanged without fabricating a
terminal frame. Shared `Scope.SINGLETON` resources remain owned by ASGI
`lifespan` (ADR 0029) and are never closed by an individual socket disconnect.

### D6 — Backpressure and monotonic deadlines (answers Q6)

One absolute monotonic deadline starts after binding and bounds the entire
connection lifetime:

- Every `CapabilityStream` pull inherits that deadline through ADR 0084.
- Every outbound `await send(...)` is also bounded by the remaining monotonic
  budget via `asyncio.timeout_at`, preventing a stalled TCP peer or full
  server send buffer from hanging an invocation past its deadline.
- A deadline expiring before `websocket.accept` closes pre-accept with `1011`.
- A deadline expiring after output has started emits `interrupted` with
  `outcome: "timed_out"` if the socket is still writable, closes with `1011`,
  and closes the owned stream.

Keepalive ping/pong cadence and reverse-proxy idle timeouts remain server or
proxy concerns, consistent with ADR 0072.

### D7 — Subprotocol negotiation (answers Q7)

Subprotocol negotiation is unsupported in the initial projection:
`websocket.accept` is called without a `subprotocol` field, and any
client-supplied `Sec-WebSocket-Protocol` header is ignored (no implicit or
weak fallback). Exact-match opt-in subprotocol declaration may be added in a
future ADR if a concrete protocol profile requires it.

### D8 — Introspection, discovery and OpenAPI separation (answers Q8)

- Each compiled `Http.websocket` exposure contributes a neutral
  `CompiledExposure` record (ADR 0070) filtered by `DiscoveryVisibility`
  (ADR 0046) before serialization.
- Public discovery metadata may expose the route path and exposure kind
  (`websocket`), but MUST omit `allowed_origins`, auth callables, internal
  binding sources and policy internals.
- WebSocket exposures are excluded from generated OpenAPI 3.1 HTTP operations
  and from Swagger UI, ReDoc and Scalar interactive HTTP forms (mirroring
  `Http.sse` in ADR 0085 D6).
- The versioned kernel introspection snapshot schema (ADR 0045) remains
  unchanged in this slice.

### D9 — Required evidence gate before maturity promotion (answers Q9)

`docs/MATURITY.md` MUST keep `WebSockets | PLANNED` until a follow-up
implementation PR (`WS-03`) delivers all of the following:

1. **In-memory ASGI 3.0 conformance suite** (`tests/http/test_websocket.py`)
   covering every row of the conformance matrix below, including compile-time
   refusals, fail-closed `Origin` rejection, pre-accept policy/input/first-pull
   refusal, empty and multi-unit streams, unexpected client frame refusal,
   pre- and post-output redaction, oversize frame refusal, zero-prefetch
   backpressure, disconnect cancellation of a suspended producer, monotonic
   deadline expiry during both pull and stalled `send`, concurrent
   `Scope.INVOCATION` isolation with `Scope.SINGLETON` preservation, and
   `asyncio.all_tasks()` parity.
2. **Real loopback network evidence** (Uvicorn or pinned RFC 6455 loopback
   client/server) proving pre-upgrade HTTP `403` on untrusted `Origin`,
   `101 Switching Protocols` framing, close codes (`1000`, `1008`, `1011`) and
   clean producer cancellation on abrupt mid-stream TCP disconnect.
3. **Governance and security updates:** `docs/public-api.json` inventory
   entries, `tests/architecture/test_public_api_surface.py` and
   `tests/architecture/test_package_boundaries.py` passing, and `docs/THREAT_MODEL.md`
   updated with the WebSocket `Origin`/disconnect threat boundary.

Meeting D9 promotes `WebSockets` from `PLANNED` to `EXPERIMENTAL` (with
provisional exports if applicable). Promotion to `IMPLEMENTED` requires
cross-platform CI stability and a separate review.

## Conformance matrix

| Core / transport fact | Initial WebSocket projection |
| --- | --- |
| Missing or untrusted `Origin` | Pre-accept `websocket.close(1008)` (HTTP `403` on upgrade); `0` DI opens. |
| Unmatched `websocket` path | Pre-accept `websocket.close(1008)`. |
| Pre-accept auth / policy / input failure | Pre-accept `websocket.close(1008)` (or `1011` for server/timeout class); `0` frames sent. |
| First-pull failure before `accept` | Pre-accept `websocket.close(1008)` or `1011`; no `websocket.accept`. |
| Data unit | One UTF-8 JSON `{"type":"unit","data":...}` frame; one pull per completed `send`. |
| Normal completion (including empty) | `{"type":"terminal","outcome":"completed","units":N}` then `websocket.close(1000)`. |
| Producer failure after output | `{"type":"interrupted","outcome":"interrupted","units":N,"error":<redacted>}` then `websocket.close(1011)`. |
| Oversize unit after output | Redacted `interrupted` frame if writable, `websocket.close(1011)`, close owned stream; never truncate or log payload. |
| Deadline expired after output | `{"type":"interrupted","outcome":"timed_out","units":N,"error":<redacted>}` if writable, then `websocket.close(1011)`. |
| Unexpected client data frame | Cancel pump, `websocket.close(1008)` if writable, same-loop stream teardown. |
| Client `websocket.disconnect` / `OSError` | No wire terminal; cancel suspended producer immediately, await same-loop DI teardown, `surviving_tasks == 0`. |
| Server / application cancellation | No wire terminal; propagate `CancelledError` unchanged. |
| Bidirectional RPC, Option B bodies, subprotocols, replay | Not supported by this projection. |

## Consequences

- `agnara-http` can add a bounded ASGI 3.0 `websocket` scope handler without
  adding third-party WebSocket dependencies or changing `agnara-core`.
- Security posture is fail-closed by construction: `allowed_origins` cannot be
  omitted or wildcarded, and policy/validation run before `websocket.accept`.
- Applications needing large structured JSON bodies over WebSockets must wait
  for a follow-up Option B ADR rather than stuffing secrets or large payloads
  into query strings.
- No public API, distribution inventory or maturity status changes until this
  ADR is accepted and implemented under a dedicated implementation Issue.

## Alternatives rejected

- **Separate `agnara-websocket` package:** rejected because WebSockets share
  the ASGI 3.0 entry point, `lifespan` container bridge, path router and
  principal extraction with `agnara-http`; splitting them would force
  duplicate ASGI composition or tight private coupling.
- **Adopting Option B (`initial_frame`) in the first slice:** rejected to keep
  pre-accept refusal semantics and avoid an inbound frame-parsing state machine
  before Option A is proven in `agnara-http`. WS-01 showed Option B remains a
  clean additive extension later.
- **Permissive or wildcard default `Origin`:** rejected because browsers send
  cookies on WebSocket upgrades and would expose Cross-Site WebSocket Hijacking
  (CSWSH) by default.
- **Using RFC 6455 close codes alone without terminal/interrupted frames:**
  rejected because close codes cannot reliably carry canonical failure codes
  and unit counts across proxies and clients.
- **Emitting WebSocket exposures into OpenAPI 3.1 HTTP paths:** rejected for
  the same reason as `Http.sse` (ADR 0085 D6): HTTP request/response schemas
  misrepresent streamed frames and interactive HTTP UIs cannot invoke them.

## Revisit when

Revisit this decision if:

- capabilities require structured JSON request bodies over WebSockets
  (evaluating Option B `initial_frame` as an additive mode);
- a concrete consumer requires exact-match `Sec-WebSocket-Protocol`
  negotiation; or
- bidirectional / multiplexed streaming sessions are proposed as a separate
  kernel streaming model beyond ADR 0084.
