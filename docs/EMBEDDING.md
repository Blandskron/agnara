# Embed Agnara in a host framework

An existing FastAPI, Starlette, Litestar or Django application can await
Agnara capabilities from its own routes through the public
`CapabilityRuntime`. The host keeps authentication, routing, requests,
responses and lifespan. Agnara evaluates the capability policy, validates
input and output, resolves dependencies and returns a canonical outcome. No
second ASGI application is mounted, and no host framework becomes an Agnara
dependency.

[ADR 0094](adr/0094-framework-neutral-embedding-contract.md) owns the contract
and [interoperability](INTEROPERABILITY.md) records the supported modes and
their evidence. The imports used here are governed by
[public-api.json](public-api.json).

| Host | Runnable example | Tests | Pinned fixture |
| --- | --- | --- | --- |
| [FastAPI](#fastapi) | [fastapi_embedding.py](../examples/fastapi_embedding.py) | [guide](../tests/docs/test_fastapi_embedding_example.py), `tests/integration/fastapi` | FastAPI 0.141.1 |
| [Starlette](#starlette) | [starlette_embedding.py](../examples/starlette_embedding.py) | [guide](../tests/docs/test_starlette_embedding_example.py), `tests/integration/starlette` | Starlette 1.6.0 |
| [Litestar](#litestar) | [litestar_embedding.py](../examples/litestar_embedding.py) | [guide](../tests/docs/test_litestar_embedding_example.py), `tests/integration/litestar` | Litestar 2.24.0 |
| [Django async views](#django-async-views) | [django_embedding.py](../examples/django_embedding.py) | [guide](../tests/docs/test_django_embedding_example.py), `tests/integration/django` | Django 6.1.4 |

The pins belong to the development workspace. They are integration evidence
for the narrow bridge shown here, not a support promise for every feature or
version of the host. Run one example and its tests from the repository root
with Python >=3.14, replacing `fastapi` with the host you need:

```bash
uv sync
uv run python examples/fastapi_embedding.py
uv run pytest tests/docs/test_fastapi_embedding_example.py tests/integration/fastapi
```

## The bridge, step by step

1. **Compose once, on the host's event loop.** Inside the host lifespan,
   declare the capabilities, freeze them with `app.compile()`, compile one
   `ExecutionPlan` per definition and build one `DIContainer` and one
   `CapabilityRuntime` over that snapshot. Keep the handle in a closure or in
   host state, never in a module global.
2. **Authenticate first.** The host verifies the credential and builds a
   `Principal` with the identity and granted scopes. An unknown credential
   produces no principal, and the examples answer 401 before they call Agnara.
   Authentication and capability authorization are independent checks: a valid
   user without the scope is still refused by the compiled policy.
3. **Pass plain values.** The host decodes the request and passes ordinary
   inputs. Requests, responses, sessions, ORM objects and credentials never
   enter `Invocation`, metadata, DI bindings or handler parameters.
4. **Invoke with a fresh context.** Each route call creates its own
   `Invocation` and `ExecutionContext` and awaits
   `runtime.invoke_result(context)`. Tasks on the owning loop may share the
   runtime. Other event loops and OS threads may not, and `asyncio.run` must
   never be nested inside a route.
5. **Map the outcome at the host boundary.** `Success.value` has already
   passed the declared `output=...` contract. `Failure` carries a
   protocol-neutral code and a caller-safe message. Use the code to choose the
   host status, and never parse exceptions or publish diagnostics.
6. **Drain, then close.** Await active calls, or cancel and await them, before
   the lifespan's `finally` awaits `runtime.aclose()`. Cancellation propagates
   as `CancelledError`. It is never a success or a canonical failure.

Demonstration credentials in these examples are fixtures. Replace the token
dictionary with the host's trusted verification. Never derive scopes or
confirmation evidence from client headers.

## The shared order example

Starlette, Litestar and Django serve the same operation. `POST /orders`
accepts an object such as `{"order_id":7}`. The handler receives an integer
and an application `Audit` port, and an explicit `dict[str, int]` output
contract validates the result. Alice holds `orders:read`. Bob is
authenticated without that scope.

| Case | Host status | Value or error |
| --- | --- | --- |
| Alice submits an integer | 200 | `{"order_id":7}` |
| Bob submits an object | 403 | `forbidden` |
| Missing or unknown credential | 401 | `unauthenticated` |
| Malformed JSON | 400 | `malformed_json` |
| Non-object JSON | 400 | `object_required` |
| Alice submits an object with a missing or string `order_id` | 422 | `invalid_input` |
| Handler failure | 500 | `internal_failure` |

After authentication, the host rejects malformed JSON and non-object bodies
with 400. For a JSON object, Agnara checks the scope before validating fields,
acquiring dependencies or running the handler. Bob therefore receives 403
even for `{"order_id":"bad"}`.
Forbidden, input, timeout and conflict outcomes map to 403, 422, 504 and 409.
Everything else falls back to 500. These mappings belong to the example.
Extend them explicitly when a capability has other outcomes, such as a
confirmation request.

The native `/health` route answers `{"status":"ok"}` without calling Agnara.
The audit port is an async singleton generator held in memory. The runtime
closes it at lifespan exit, on normal and exceptional paths. It is neither
durable storage nor a transaction.

## FastAPI

`build_application()` declares `orders.summary` with the `orders:read` scope
and a `dict[str, str]` output contract. `compile_embedded()` freezes the
registry and builds the runtime, and `build_host()` calls it inside the async
lifespan.

| Request | Host status | Body |
| --- | --- | --- |
| Alice reads `/orders/A-1` | 200 | `{"order":"A-1","status":"shipped"}` |
| Bob lacks `orders:read` | 403 | `{"error":"forbidden"}` |
| Unknown or missing credential | 401 | `{"detail":"unauthenticated"}` |
| Native `/health` | 200 | `{"status":"ok"}` |

`correlate()` accepts an optional request label of up to 128 characters in an
explicit token grammar and drops anything else. The label is correlation data
only. It cannot select an execution, grant authority, confirm an operation or
deduplicate work.

This example maps every canonical failure to 403, because scope denial is the
only failure its deterministic handler can produce. A larger application needs
separate mappings for invalid input, timeout, conflict and internal failure.
To serve native FastAPI routes beside a compiled `agnara-http` surface, see
the [side-by-side fixture](../tests/reference_apps/side_by_side_fastapi.py).

## Starlette

The host decodes JSON itself and rejects non-object bodies before it invokes
the capability. The fixture is in-process and configures no request-size limit
or deployment middleware. Starlette stays responsible for both.

## Litestar

The native route calls `Request.json()` and catches Litestar's
`SerializationException` for malformed JSON. An empty body decodes as null and
therefore yields `object_required`.

The example installs its manager through `Litestar(lifespan=[lifespan])`. The
in-process driver enters `host.lifespan()` on the same loop as its calls,
while a real ASGI server drives startup and shutdown. Native OpenAPI
generation is disabled (`openapi_config=None`) and no Agnara schema is merged
into it. See Litestar's
[application lifespan documentation](https://docs.litestar.dev/2/usage/applications.html).

Litestar wraps an error raised by the host lifespan in an `ExceptionGroup`.
The exceptional-exit test checks the contained error as well as cleanup, and
the example does not swallow it.

## Django async views

`drive()` creates an `ASGIRequest` with `AsyncRequestFactory` and awaits the
native view. That exercises view input and response handling, not an ASGI
server, URL resolver, middleware, authentication backend, sessions or CSRF
enforcement. Django documents this
[testing boundary](https://docs.djangoproject.com/en/6.1/topics/testing/advanced/#asyncrequestfactory).
The view decodes `request.body` with the standard-library JSON decoder, so an
empty or wrongly encoded body is `malformed_json`. Unsupported methods answer
405 with `Allow`.

`configure_demo()` sets minimal settings only when none are configured, and
importing the example has no side effects. Existing projects keep their own
settings and initialization.

Django has no lifespan of its own here, so ownership is explicit.
`Host.lifespan()` is an async context manager written by the example, not a
Django API:

```python
state = State()
host = build_host(state)
async with host.lifespan():
    status, body = await drive(host)
```

These names come from the example source. The context manager does not drain
unrelated work. Do not create the runtime in `AppConfig.ready()` or a module
global. Async views under WSGI use one-off event loops, as Django's
[async guide](https://docs.djangoproject.com/en/6.1/topics/async/) explains,
so this fixture is not a WSGI or synchronous bridge. Separate
[Django fixtures](../tests/integration/django/test_embedding.py) cover nested
calls and explicit idempotency.

## Evidence and limits

The guide tests check refusal before port and handler effects, native route
independence, overlapping principal and context isolation, same-loop cleanup,
propagated cancellation, redacted handler failure and exceptional host exit.
The installed-wheel lane runs the exact example sources outside the checkout.
See the [coverage table](INTEROPERABILITY.md#installed-candidate-wheel-guide-coverage).

This is the complete-result bridge. It adds no automatic lifespan for mounted
children, merged OpenAPI, retry, streaming projection, ORM adapter, synchronous
bridge or durable work. The host remains responsible for its middleware and
deployment.
