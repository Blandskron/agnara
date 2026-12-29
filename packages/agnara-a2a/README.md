# agnara-a2a

`agnara-a2a` is the **provisional** Agent-to-Agent adapter introduced in
Agnara 1.0.4. Install it at the same version as `agnara`:

```bash
pip install "agnara-a2a==1.1.0"
```

It serves the
[ADR 0098](https://github.com/Blandskron/agnara/blob/main/docs/rfc/0010-a2a-initial-projection.md#wire-contract)
complete-result profile; [ADR 0099](https://github.com/Blandskron/agnara/blob/main/docs/rfc/0010-a2a-initial-projection.md#provisional-surface)
records its names, signatures and dependency pin.

The profile is deliberately narrow: one capability per surface, JSON-RPC 2.0
at A2A revision `1.0`, one immediate `Message` per `SendMessage`, and no
tasks, streaming, push notifications, extended or signed cards. It is not a
support claim. The [runnable guide](https://github.com/Blandskron/agnara/blob/main/docs/A2A_SERVICE.md) links official-client,
installed-wheel and bounded Uvicorn/h11 loopback tests in the
cross-platform CI matrix. Its optional application-owned disconnect recipe
adds cooperative cancellation without changing adapter defaults or exports.
Those fixtures do not certify a deployment or promote host support/stability.

The adapter depends on the exact `agnara` kernel and on
`a2a-sdk[http-server]==1.3.0`. It does not depend on sibling adapters.

```python
from agnara_a2a import A2a, A2aAgentCard, build_a2a_app

a2a = A2a(app)
a2a.skill(add, id="add", name="Add", description="Adds two integers", tags=("math",))

asgi = build_a2a_app(
    a2a.compile(),
    plans,
    container,
    card=A2aAgentCard(name="Calculator", description="Adds numbers", version="2026.10"),
    url="https://agents.example/calculator/",
    principals=resolve_principal,  # authenticated ASGI scope -> Principal | None
    challenge='Bearer realm="agents.example"',
)
```

`principals` is required: the host authenticates the caller, and returning
`None` refuses the request with `401` before its body is parsed. The host
mounts the application at `url`, owns the DI container and closes it after the
application's lifespan.

Every export is `provisional`: it may change in a minor release after a
reviewed decision. See the [public API policy](https://github.com/Blandskron/agnara/blob/main/docs/PUBLIC_API.md) and
[maturity matrix](https://github.com/Blandskron/agnara/blob/main/docs/MATURITY.md).
