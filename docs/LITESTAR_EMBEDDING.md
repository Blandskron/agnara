# Embed Agnara in Litestar

Native Litestar routes can await a compiled `CapabilityRuntime` without
mounting a second ASGI application. Litestar owns authentication, requests,
responses and lifespan; Agnara owns capability policies, input/output
validation, dependency resolution and canonical outcomes.

Run [examples/litestar_embedding.py](../examples/litestar_embedding.py)
from the repository root with Python >=3.14:

```bash
uv sync
uv run python examples/litestar_embedding.py
uv run pytest tests/docs/test_litestar_embedding_example.py tests/integration/litestar
```

The optional fixture pins Litestar 2.24.0 and uses the
[public Agnara API](public-api.json). See the [embedding contract](adr/0094-framework-neutral-embedding-contract.md)
and [interoperability limits](INTEROPERABILITY.md).

## Native host boundary

See the [shared authentication and status table](INTEROPERABILITY.md#starlette-and-litestar-order-examples) for Alice and Bob.

The native `/health` route returns `{"status":"ok"}` without invoking Agnara.
`POST /orders` accepts an object such as `{"order_id":7}`. Its handler receives
an integer and an application `Audit` port, never a Litestar request or bearer
credential. An explicit `dict[str, int]` output contract validates success
before the host creates a JSON response.

The native route calls `Request.json()`, catches Litestar's
`SerializationException` for malformed JSON and rejects non-object bodies.
An empty body decodes as null and therefore yields `object_required`. Agnara
validates the plain payload against the compiled schema. The scope policy runs before input
validation, dependency acquisition and handler effects; Bob's malformed
capability input still yields a policy refusal. Credentials and raw request
metadata never enter `Invocation` or DI. This small in-process fixture does
not tune Litestar's request-size limits or deployment middleware.

## Lifespan and resources

Follow the [shared resource lifecycle](INTEROPERABILITY.md#resource-ownership) for same-loop ownership, cancellation and cleanup.

The example installs its manager through `Litestar(lifespan=[lifespan])`.
The in-process driver enters `host.lifespan()` on the same loop as its calls.
A real ASGI server drives startup/shutdown instead. Native OpenAPI generation
is disabled here (`openapi_config=None`); no Agnara schema is merged into it.
See Litestar's [application lifespan documentation](https://docs.litestar.dev/2/usage/applications.html).

Litestar's event-emitter task group wraps a raised host-lifespan error in an
`ExceptionGroup`. The exceptional-exit test checks the contained error as well
as resource cleanup; the example does not swallow that host exception.

## Canonical results and evidence

The host applies the [shared error mapping](INTEROPERABILITY.md#error-mapping).

The [example tests](../tests/docs/test_litestar_embedding_example.py) drive
real ASGI calls without a network server. They check refusal before port/handler
effects, native route independence, overlapping principal/context isolation,
same-loop cleanup, propagated cancellation, redacted handler failure and an
exceptional host exit. The demonstration prints the success/refusal cases and
cleanup; concurrency and cancellation are exercised by those tests.

This is the existing complete-result bridge. It adds no automatic mounted-child
lifespan, merged OpenAPI, retry, streaming projection, ORM adapter or durable
work. Litestar remains responsible for its native middleware and deployment.
