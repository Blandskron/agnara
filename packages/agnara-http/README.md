# agnara-http

HTTP/ASGI projection of Agnara capabilities: explicit routing and bindings,
canonical result mapping, OpenAPI, optional documentation UIs and a filtered
read-only Explorer.

```bash
pip install "agnara-http==1.1.0"
```

Import the fourteen stable composition names from `agnara_http`. The
[public composition guide](https://github.com/Blandskron/agnara/blob/main/docs/HTTP_COMPOSITION.md) contains a complete
application, binding syntax, lifecycle configuration and limits.
The [API reference](https://github.com/Blandskron/agnara/blob/main/docs/API_REFERENCE.md) lists the governed exports.
Implementation modules carry no separate public compatibility promise.

This package pins the exact synchronized `agnara` version and has no runtime
dependency on a web framework, server, schema library or sibling adapter.
See the [changelog](https://github.com/Blandskron/agnara/blob/main/CHANGELOG.md).

## Compilation and request execution

`Http.compile()` resolves declarations against a frozen capability registry,
compiles execution plans, checks bindings and route collisions, and returns an
immutable ASGI 3 `HttpApplication`. Each compiled surface belongs to one worker
event loop. Its DI container owns provider resources; ASGI lifespan closes
singletons even when no custom application lifecycle callback is configured.
Drain requests before shutdown and keep lifespan enabled on the server.

The compiled route trie prefers static segments and preserves significant
trailing slashes. A method mismatch produces `405` with `Allow`; `HEAD` can
reuse a `GET` route while suppressing body bytes. Explicit bindings select
path, query, header, JSON body, cookie, form or upload inputs. Body reading and
multipart parsing are bounded, and duplicate scalar values are refused.
Wire materialization and schema validation run inside the shared invocation
boundary after authorization and before dependency acquisition.

**HTTP routes run as the anonymous principal.** A capability with required
scopes therefore answers `403`, and nothing here verifies credentials. To serve
authenticated callers, embed the runtime in a host framework that owns identity,
as the [embedding examples](https://github.com/Blandskron/agnara/blob/main/docs/INTEROPERABILITY.md#validated-integration-evidence) show. Only `HttpExplorer`
takes a principal resolver, for its own read-only view. Policies always run
before handler effects, and a hidden documentation operation is still subject to
them; discovery is not an access-control mechanism.

Complete-result execution validates an explicit `output=...` contract before
serialization. Successful values are converted to deterministic UTF-8 JSON;
`None` produces a bodyless `204`. Canonical and transport failures use reviewed
RFC 9457 `application/problem+json` mappings with redacted unexpected errors.
Output conversion is a transport boundary, not a replacement for the kernel's
declared output validation. See the
[schema guide](https://github.com/Blandskron/agnara/blob/main/docs/SCHEMA_CONTRACTS.md).

## Streaming

`Http.sse` projects declared async-generator capabilities through a GET-only
Server-Sent Events endpoint. It delays response commitment until a first unit
or terminal outcome, validates declared output units, preserves pull-based
demand, and owns disconnect cancellation and resource cleanup. Replay and
keepalive scheduling are outside this contract. See the
[SSE guide](https://github.com/Blandskron/agnara/blob/main/docs/HTTP_COMPOSITION.md#sse-example).

`Http.websocket` projects the same kind of capability over a WebSocket. It is
**experimental**: server-to-client frames only, an explicit list of allowed
origins and a 65,536-byte default frame limit. See the
[WebSocket guide](https://github.com/Blandskron/agnara/blob/main/docs/HTTP_COMPOSITION.md#websocket-example).

## OpenAPI, documentation and discovery

OpenAPI 3.2 is projected from compiled HTTP exposures, shared schemas and
explicit operation publication metadata. The compiled output contract becomes
the 200 JSON response schema; omitted or explicit `Any` stays unconstrained.
`None` gives a bodyless 204 and HEAD has no response content. Streaming routes
are absent from OpenAPI, because their unit and terminal schemas have no
reviewed projection.

`HttpDocumentation` selects independent schema and built-in UI surfaces. Its
default is pinned, self-hosted Swagger UI at `/docs` with `/openapi.json`.
Swagger UI, ReDoc and Scalar remain optional consumers of the generated
document. Providers declare tested versions and fail explicitly for unsupported
requests; selecting a renderer does not establish complete OpenAPI conformance.
Try-it is off by default. CDN resources require explicit exact-origin
permission, exact versions, integrity metadata and the corresponding CSP.

`HttpExplorer` is publicly composable and separately authorized. It reads the
filtered protocol-neutral snapshot, not OpenAPI alone. The read-only shell
uses no JavaScript, stylesheet or external asset; a hidden capability and an
absent one return the same `404`. The separate JSON discovery endpoint and
third-party provider extension remain internal.

Filtering and authorization precede publication. Human UIs and machine-readable
schema publication can be configured independently. See
[HTTP composition](https://github.com/Blandskron/agnara/blob/main/docs/HTTP_COMPOSITION.md),
[introspection](https://github.com/Blandskron/agnara/blob/main/docs/CLI_SPEC.md#filtered-capability-discovery) and
[current maturity](https://github.com/Blandskron/agnara/blob/main/docs/MATURITY.md).

## Evidence and limits

`uv run pytest tests/http tests/architecture` verifies routing, bindings,
composition, lifespan, output, discovery and boundary rules. Dedicated CI
browser jobs exercise pinned documentation renderers and Explorer; ordinary
test runs omit those browser cases unless explicitly enabled. Accessibility
and responsive smoke tests are not WCAG certification or complete protocol
conformance.

The adapter does not supply an ASGI server, credential verifier, session store,
CORS, compression or static-file middleware. Deployment concerns remain
host-owned under ADR 0072. See
[architecture](https://github.com/Blandskron/agnara/blob/main/ARCHITECTURE.md) for package boundaries and the
[maturity inventory](https://github.com/Blandskron/agnara/blob/main/docs/MATURITY.md) for remaining work.
