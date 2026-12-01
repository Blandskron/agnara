# Streaming a capability over WebSockets (experimental)

For protocol-neutral Python consumption, see [direct streaming](DIRECT_STREAMING.md).
For HTTP server-sent events, see [HTTP SSE streaming](HTTP_SSE.md).

Use `Http.websocket` to project an explicitly declared capability stream over
an ASGI 3.0 `websocket` scope (ADR 0104). This surface is `EXPERIMENTAL`. Each
successful unit becomes one finite UTF-8 JSON text frame (`unit`); a terminal
frame (`terminal` or `interrupted`) distinguishes normal completion from a
failure after output.

## Run the example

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

## Declare and compose

The `rows` capability is an async generator with `streaming=True` and an
explicit `output=dict[str, int]`. The runtime validates every yielded unit
against that output contract before encoding a WebSocket text frame.

The `count` input has an explicit query binding and `allowed_origins` is
required and fail-closed:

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
`dependencies` are explicitly defined there. `allowed_origins` rejects empty
sets, wildcards (`*`) and invalid origins at compile time. Only handshake-bound
inputs (`PATH`, `QUERY`, `HEADER`, `COOKIE`) are permitted; `BODY`, `FORM`,
`UPLOAD` and `OpenApiOperation` are rejected at compile time.

## Read success, refusal and failure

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

## Backpressure, disconnect and limits

Delivery is pull-coupled: the adapter sends one unit before pulling the next,
so a slow consumer applies backpressure directly to the producer. A background
receiver watches `websocket.receive` for `websocket.disconnect` or unexpected
inbound client frames; either cancels the producer immediately (closing with
`1008` on unexpected client frames) and awaits same-loop DI teardown.

`max_frame_bytes` defaults to `65_536` bytes. Subprotocol negotiation
(`subprotocol=None`), bidirectional RPC and OpenAPI projection are unsupported.
See [ADR 0104](adr/0104-initial-websocket-streaming-projection.md) and
[HTTP composition](HTTP_COMPOSITION.md) for the full contract.
