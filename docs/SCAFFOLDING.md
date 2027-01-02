# Scaffolding and the project manifest

`agnara project create` and `agnara app create` write ordinary Python that can
be read, tested and changed without the generator. This page explains what
they generate, why it has that shape and how `agnara.toml` records it. The
[CLI specification](CLI_SPEC.md) owns the commands and their options, and the
[application model](APPLICATION_MODEL.md) owns what an app is.

A generated layout has to earn its files. The generators aim for separation of
concerns, low coupling, discoverability and room to grow. They must not
produce dozens of meaningless empty files.

## Default layout: modular hexagonal

`agnara app create payments --with http,mcp` inside a project named `commerce`
writes:

```text
src/commerce/apps/payments/
├── __init__.py
├── module.py
├── domain/
│   ├── __init__.py
│   ├── errors.py
│   ├── models.py
│   └── value_objects.py
├── application/
│   ├── __init__.py
│   ├── capabilities.py
│   ├── contracts.py
│   └── ports.py
├── adapters/
│   ├── __init__.py
│   ├── inbound/
│   │   ├── __init__.py
│   │   ├── http.py
│   │   └── mcp.py
│   └── outbound/
│       ├── __init__.py
│       └── memory.py
└── tests/
    ├── __init__.py
    └── test_capabilities.py
```

With the default `core` profile and no `--with`, `adapters/inbound/` contains
only `__init__.py`. [Other profiles](CLI_SPEC.md#profiles-and-shorthands)
generate inbound modules even when you omit `--with`.

The app includes a domain, an application port, capabilities that depend
on it, an in-memory outbound adapter that implements it, and passing tests.
Its example is a neutral `Record` with a `Reference`, because an app may be
called `payments`, `catalog` or `users` and nobody wants to delete an invented
banking domain first.

### What belongs in each layer

| Location | Holds | Must not contain |
| --- | --- | --- |
| `domain/` | Entities, value objects, domain errors, pure services and invariants. | Framework or application imports. |
| `application/` | Capability handlers, use cases, input and output contracts, and the ports they need. Small Agnara core authoring types are allowed. | Transports or adapter imports. |
| `application/contracts.py` | The transport-neutral types and Protocols this app offers. It is the only module another app may import. | Implementation. |
| `application/ports.py` | What this app requires from elsewhere. Internal. | A public surface for other apps. |
| `adapters/inbound/` | Protocol projections into capabilities: HTTP routes, MCP tools, A2A skills, event consumers or commands. | Business rules. |
| `adapters/outbound/` | Implementations of the application ports: databases, caches, REST clients, publishers or object storage. An app may have none. | Business rules. |
| `module.py` | Registration of the app's metadata, capabilities, exposures, providers and policies. Keep it small. | Anything else. It is the only non-test module that knows both the application and its adapters. |
| `tests/` | App-local tests. Project-wide conformance and integration tests live in the root `tests/`. | |

The generated root `tests/test_architecture.py` rejects imports of another
app's internals and allows only its exact `application.contracts` module. It
resolves relative imports and imports no application code. See ADR 0061 and
ADR 0066 in the [decision index](adr/README.md).

### Generated inbound adapters

A generated `adapters/inbound/<protocol>.py` imports only this app's
application layer. It names the capabilities it projects in `EXPOSED` and
documents the wiring. It does not import an Agnara adapter distribution,
because a generated project depends on `agnara` alone. Add the published
adapter you need, such as `agnara-http` or `agnara-mcp`, to the project's
dependencies at the same version, then wire it against `EXPOSED`. The
capabilities stay as they are, and no HTTP or MCP import appears outside the
file that owns that protocol. See ADR 0063.

### Why not global layers

Repository-wide `controllers/`, `services/`, `repositories/` and `models/`
folders couple unrelated domains as a system grows. One folder per bounded
context keeps cohesion inside the business module and makes its boundary
visible. A large app may later group its application layer by feature
(`create_payment/`, `refund_payment/`) without changing runtime semantics:
directory layout is a developer choice, not a capability type.

## Minimal layout

`agnara app create health --architecture minimal` writes `module.py`,
`capabilities.py` and tests, for very small capabilities, experiments and
examples. A minimal app publishes no cross-app contract. Needing one is a
reason to move to the modular layout by hand. No command refactors an existing
app, and none may be added without a migration plan that preserves user code.

`vertical` is a reserved architecture name without a template. Each template
becomes a maintained public contract, so none is added casually.

## Rules every generator follows

- Build the complete plan before touching the filesystem. `--dry-run` and
  `--json` render that same plan, so a preview cannot disagree with the result.
- Detect conflicts against the whole plan and refuse to replace a file unless
  `--overwrite` is given.
- Produce identical bytes for identical input, with `\n` line endings and no
  timestamps.
- Never prompt, and never delete a modified file.
- Generate executable examples and minimal comments. Choose no database, cloud
  or configuration source on the user's behalf, and add no empty file because
  a template expects one.

`agnara project create` declares no example capability: `agnara app create` is
where capabilities arrive. It does establish the composition root that every
tool reads, so `agnara inspect commerce.bootstrap:app --path src` works
immediately. `settings.py` reads no environment, because where configuration
comes from is a security decision. See ADR 0060.

### Project and app names

Use a name such as `order_service`. Start with a lowercase ASCII letter and
use only `a`–`z`, digits and underscores. Project names must also end in a
letter or digit because they become distribution names. An app can end in
an underscore, as in `class_`. Avoid Python keywords, Windows device names
and names the generated code or layout reserves.

The CLI uses the spelling you supply in imports, paths and TOML. It rejects
names such as `café`, `東京` and `_demo` before creating files. Choose a
valid spelling yourself, for example `cafe` or `demo`. Both commands validate
the complete proposed `agnara.toml` during planning, including on `--dry-run`.
If the new declaration would conflict with an existing module or path, the
original manifest and project files stay untouched. The CLI replaces an
existing manifest only after writing the other files. If replacement fails,
it undoes its own writes and leaves files edited by another writer alone.

## Project manifest

`agnara.toml` is an explicit, versionable description of a project for people,
CLI tooling and coding agents:

```toml
[project]
name = "commerce"
python = ">=3.14"

[defaults]
architecture = "modular-hexagonal"

[apps.payments]
module = "commerce.apps.payments"
path = "src/commerce/apps/payments"
architecture = "modular-hexagonal"
exposures = ["http", "mcp"]
```

| Key | Rule |
| --- | --- |
| `[project] name` | Required. A valid Python identifier. |
| `[project] python` | Optional non-empty string. It is deliberately not parsed as a version specifier. |
| `[defaults] architecture` | Optional: `modular-hexagonal`, `minimal` or `vertical`. |
| `[apps.<name>] module`, `path` | Required, and unique across apps. `path` is relative, uses `/` and may not contain `..`, because generators write to it. |
| `[apps.<name>] architecture` | Optional. Inherits the project default. |
| `[apps.<name>] exposures` | Optional list of `http`, `mcp`, `a2a`, `tasks` or `events`, without repetition. |

An unknown table or key is rejected rather than ignored, so a typo fails
instead of silently disabling an app. A manifest written for a newer format is
therefore refused by an older CLI. Declaration order is preserved. ADR 0059
records these decisions.

The manifest describes composition *intent*. Python composition remains the
runtime truth and stays available for advanced cases. `agnara apps` reports
what the file declares without importing anything, and
`agnara doctor --runtime` compares it with a loaded application. The manifest
is not a place for secrets, which belong in environment or provider
configuration.

It is a separate file, rather than a table in `pyproject.toml`, because it is
easier to locate and to modify safely, is independent of the build backend and
can describe more than one deployable runtime. Unlike Django's
`INSTALLED_APPS`, it is not the only composition mechanism: Python composition
stays typed and inspectable.
