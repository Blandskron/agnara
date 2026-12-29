# External standards and research

Current framework behavior is specified in the linked contracts and tested in
the repository. The earlier investigations, including individual browser
measurements and ecosystem snapshots, are preserved in
[Git history](https://github.com/Blandskron/agnara/blob/fd21a83956579740e7cc9de25c7d2a16b77f5757/docs/REFERENCE_RESEARCH.md).

## OpenAPI and documentation providers

Agnara projects the compiled HTTP exposures to OpenAPI. Documentation
providers consume that projection. [ADR 0018](adr/0018-replaceable-documentation-providers.md)
records the provider boundary. [HTTP composition](HTTP_COMPOSITION.md) owns
the supported OpenAPI versions, provider behavior and asset configuration.
[Quality gates](../QUALITY_GATES.md) defines browser conformance.

- [OpenAPI Specification](https://spec.openapis.org/oas/)
- [Swagger UI](https://github.com/swagger-api/swagger-ui)
- [ReDoc](https://github.com/Redocly/redoc)
- [Scalar](https://github.com/scalar/scalar)
- [Subresource Integrity](https://www.w3.org/TR/SRI/)
- [Content Security Policy Level 3](https://www.w3.org/TR/CSP3/)

## Protocols and telemetry

| Subject | Primary sources | Agnara contract or research |
| --- | --- | --- |
| MCP | [Model Context Protocol](https://modelcontextprotocol.io/specification) and [Python SDK](https://github.com/modelcontextprotocol/python-sdk) | [Pinned conformance profile](MCP_TOOLS.md#conformance-evidence) |
| A2A | [Specification repository](https://github.com/a2aproject/A2A) and [Python SDK](https://github.com/a2aproject/a2a-python) | [Provisional surface](rfc/0010-a2a-initial-projection.md#provisional-surface) and [feasibility evidence](research/a2a-initial-feasibility.md) |
| AsyncAPI and events | [AsyncAPI specification](https://github.com/asyncapi/spec) and [CloudEvents specification](https://github.com/cloudevents/spec) | [Event projection research](rfc/0011-event-initial-projection.md) |
| OpenTelemetry | [Python instrumentation](https://opentelemetry.io/docs/languages/python/instrumentation/) and [Metrics API](https://opentelemetry.io/docs/specs/otel/metrics/api/) | [Telemetry guide](TELEMETRY.md) |

## llms.txt

The [llms.txt proposal](https://llmstxt.org/) describes a Markdown discovery
index. [ADR 0053](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0053-llms-txt-documentation-index.md) records why the
public documentation index is independent of runtime capability discovery.
[Documentation discovery](DOCUMENTATION_MCP.md#source-files-and-regeneration) records the sources and generation
commands in this checkout.

## Python and tooling

The [Python 3.14 release notes](https://docs.python.org/3/whatsnew/3.14.html)
describe the language baseline. [Quality gates](../QUALITY_GATES.md) owns
the supported validation commands using [uv](https://docs.astral.sh/uv/),
[Ruff](https://docs.astral.sh/ruff/) and [ty](https://docs.astral.sh/ty/).
The [application model](APPLICATION_MODEL.md) records how Agnara uses
[Django-style project and app ergonomics](https://docs.djangoproject.com/en/6.0/intro/tutorial01/)
for capability composition.

## Schema adapter experiments

Both prototypes implement the [schema port](SCHEMA_CONTRACTS.md) structurally
without adding a production dependency. Both handle collections, unions and
annotated constraints. Neither experiment selects a default or establishes
performance.

| Boundary | msgspec 0.21 | Pydantic 2.9+ |
| --- | --- | --- |
| Strict conversion | `convert` builds structs and dataclasses from mappings and can turn lists into tuples or sets. | `TypeAdapter` builds models from mappings. Strict Python dataclass validation requires an instance. |
| Compilation | JSON Schema 2020-12 support is checked at startup. Each caller receives a fresh mapping decoded from immutable bytes. | Schema generation checks annotation support and produces mappings on demand. |
| Failure path | Formatted messages identify fields and list indices. Ambiguous dictionary keys leave the path empty and the provider location in the message. | The first error's structured location preserves dictionary keys. The prototype discards additional errors. |

The msgspec prototype lacks a reusable public converter for Python values.
Measure repeated conversion costs before drawing conclusions about hot paths.

```console
uv run pytest tests/experiments/test_msgspec_schema_adapter.py tests/experiments/test_pydantic_schema_adapter.py
```

## Reproducing adapter and worker experiments

Run from the repository root. These fixtures document feasibility. Consult the
[maturity matrix](MATURITY.md) before using a projection in an application.

### A2A probe

Use the isolated SDK environment. See the [feasibility report](research/a2a-initial-feasibility.md) for wire limits.
[Full setup, safety constraints and observations](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/experiments/a2a/README.md).
[Recorded output](../experiments/a2a/observed-windows.json).

```powershell
uv venv experiments/a2a/.venv --python 3.14.4
uv pip sync --require-hashes --python experiments/a2a/.venv/Scripts/python.exe experiments/a2a/requirements.lock
experiments/a2a/.venv/Scripts/python.exe experiments/a2a/probe.py
```

```powershell
uv pip install --no-deps --python experiments/a2a/.venv/Scripts/python.exe ./packages/agnara
experiments/a2a/.venv/Scripts/python.exe -m experiments.a2a.fixture_probe
```

### Event broker probe

Use PowerShell 7, a running Linux Docker engine and CPython 3.14.4.
The runners create disposable RabbitMQ containers on loopback and remove
their containers and anonymous volumes on exit. Use the isolated lockfile.
The fixture tests delivery and replay against a SQLite read model.
[Full setup, safety constraints and observations](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/experiments/events/README.md).

```powershell
uv venv experiments/events/.venv --python 3.14.4
uv pip sync --require-hashes --python experiments/events/.venv/Scripts/python.exe experiments/events/requirements.lock
uv pip install --no-deps --python experiments/events/.venv/Scripts/python.exe ./packages/agnara
& ./experiments/events/run.ps1
```

```powershell
uv pip install --no-deps --python experiments/events/.venv/Scripts/python.exe ./packages/agnara ./packages/agnara-events
& ./experiments/events/run_evt03.ps1
```

### Durable worker probe

The worker uses a private temporary directory and terminates its own children. Run with assertions enabled.
[Full setup, safety constraints and observations](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/experiments/durable/README.md).
[Recorded output](../experiments/durable/observed-windows.json).

```sh
uv sync --locked
uv run python scripts/check_public_imports.py experiments/durable
uv run python -m experiments.durable.probe
```

### WebSocket probe

The harness uses local ASGI and TCP loopback. It does not validate a production server.
[Full setup, safety constraints and observations](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/experiments/websocket/README.md).
[Recorded output](../experiments/websocket/observed-windows.json).

```sh
uv sync --locked
uv run python scripts/check_public_imports.py experiments/websocket
uv run python -m experiments.websocket.probe
```
