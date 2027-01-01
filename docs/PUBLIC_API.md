# Public API Stability

This document owns Agnara's Python compatibility policy. The exact, ordered
inventory is [`public-api.json`](public-api.json); the generated
[API reference](API_REFERENCE.md) is a reader-facing projection of that
inventory and does not create a second contract.

## Current 1.x public API stability contract

The manifest classifies **193 exports across 13 modules**: 193
distinct names at 193 canonical import paths. The current 1.x contract contains
the 166 `stable` names; the 8 `agnara_a2a` names (ADR 0099) and 19
`agnara_events` names (ADR 0103) are `provisional`.
Leaf-module re-export aliases are no longer in `__all__` and are not
supported public API.

`stable` means a name, its canonical import path, signature, and documented
behaviour are compatible throughout the current major line. `provisional`
means the name is governed and importable, but its signature and behaviour may
change in a minor release after a reviewed decision; it is not part of the 1.x
compatibility promise. Only `agnara_a2a` (ADR 0099) and `agnara_events`
(ADR 0103) use it, by proposed architecture decision. `experimental` remains
vocabulary for a future deliberate classification and does not occur in the
current inventory. `internal` names are outside the manifest and have no
compatibility promise.

## Canonical modules

| Distribution | Module | Stable exports |
| --- | --- | ---: |
| `agnara` | `agnara` | 41 |
| `agnara` | `agnara.di` | 9 |
| `agnara` | `agnara.execution` | 32 |
| `agnara` | `agnara.exposure` | 7 |
| `agnara` | `agnara.introspection` | 23 |
| `agnara` | `agnara.policy` | 1 |
| `agnara` | `agnara.schema` | 13 |
| `agnara-a2a` | `agnara_a2a` | 0 (8 `provisional`) |
| `agnara-cli` | `agnara_cli` | 4 |
| `agnara-events` | `agnara_events` | 0 (19 `provisional`) |
| `agnara-http` | `agnara_http` | 14 |
| `agnara-mcp` | `agnara_mcp` | 20 |
| `agnara-telemetry` | `agnara_telemetry` | 2 |

All non-private implementation modules outside this table are internal unless
their names are re-exported from a governed module listed above.

## Canonical spelling and authority

```python
# Dependency injection
from agnara.di import DIRegistry

# Introspection snapshot
for application in snapshot.applications:
    print(application.name)
```

`agnara.di` is the supported DI entry point; `agnara.core.di` is an
implementation namespace. `IntrospectionSnapshot.applications` and the
top-level JSON `applications` field name compiled applications.
`ApplicationDescriptor.apps` names bounded contexts within an application.

`ExecutionContext.principal` must be a `Principal`; a token, claims mapping or
host session is not accepted as authority. `principal`,
`confirmation_evidence` and `idempotency` are read-only after construction.
Supply them from the composition root that verified the caller. `state` and
`tracking_id` are mutable but grant no authority.

In the current checkout, `Principal` requires a string identity (`TypeError`)
with at least one non-whitespace character (`ValueError`). It preserves
the supplied spelling. Verify the identity before construction. A host
without a verified actor should use `AnonymousPrincipal` for anonymous
access or refuse the request.

Principal metadata is a detached read-only mapping. Use plain string keys
and facts of type `str`, `bytes`, `bool`, `int`, `float` or `None`. Nested
mappings become read-only copies, lists and tuples become tuples, and sets
become frozensets. The constructor refuses cycles, nesting beyond 64 levels
and unsupported objects. Project application types to safe facts first,
for example `str(tenant_id)` for a UUID or a string enum's `.value`.
Keep working data in `ExecutionContext.state`. When verified facts change,
construct a new principal. Scopes remain a `frozenset`.

## Enforcement

The architecture tests compare each literal `__all__` to the manifest, ensure
every listed value imports, and require every governed export to be stable.
The installed-artifact gate imports every stable canonical value after wheels
are installed outside the checkout.

```bash
python scripts/check_public_imports.py path/to/application
python scripts/check_distributions.py --workspace . --require-installed
```

The first command also audits imports in Markdown and `.txt` Python fences,
including the agent reading corpus. Repository
examples and current guides use only governed paths; ADR and RFC research may
discuss internal implementation without making it a public API.

## 1.x compatibility contract

Within 1.x, removing or moving a stable name, changing a signature
incompatibly, narrowing accepted input, changing documented result or failure
semantics, or changing a documented emitted schema incompatibly requires a new
major release. A minor release may add a new name, optional parameter, optional
output field, failure code for a previously unclassified condition, or telemetry
attribute.

A stable name deprecated in `1.n` may not be removed before `2.0`. A
deprecation includes a changelog entry, replacement and migration guidance.
Security repairs may shorten this path only when the changelog records why
without exposing embargoed details.

The current checkout applies this exception to
[introspection revision 2](CLI_SPEC.md#reading-snapshot-version-2). Revision 1
could present withheld risk and confirmation as safe defaults. Consumers
must check the snapshot version and publication decision before interpreting
metadata. Rebuild each viewer's snapshot from the unfiltered source.

Adapters retain their own contracts: HTTP status/problem/SSE projections and
MCP result projections must remain compatible inside their major line. A
transport adapter must not weaken an `agnara` core commitment. Schema contracts
cover documented accepted and required shapes, not incidental `repr`, exception
message wording, dictionary order, or private implementation classes.
