# Agnara

Agnara is a Python 3.14+ capability runtime. Define a business operation once,
then call it from Python or expose it through HTTP and MCP. The
standard-library kernel compiles contracts, policies and dependencies before
invocation, so a rule changed in one place holds at every entry point.

## Install

```bash
python -m pip install "agnara==1.1.0" "agnara-http==1.1.0" "agnara-mcp==1.1.0"
```

Install only the packages you need, all at the same version. Conventional
CPython 3.14 and 3.15 are supported. See the
[tested platforms](PERFORMANCE.md#python-315-support-review).

| Package | Adds | Stability |
| --- | --- | --- |
| [agnara](packages/agnara/README.md) | The kernel: capabilities, policies, dependencies and direct calls | Stable |
| [agnara-http](packages/agnara-http/README.md) | ASGI, OpenAPI 3.2, documentation UIs, server-sent events | Stable, except experimental WebSockets |
| [agnara-mcp](packages/agnara-mcp/README.md) | Tools for MCP clients, with authorization | Stable |
| [agnara-cli](packages/agnara-cli/README.md) | Project scaffolding, inspection and diagnostics | Stable |
| [agnara-telemetry](packages/agnara-telemetry/README.md) | OpenTelemetry metrics and spans | Stable |
| [agnara-a2a](packages/agnara-a2a/README.md) | One skill for other agents, complete results only | Provisional |
| [agnara-events](packages/agnara-events/README.md) | Inbound CloudEvents and AsyncAPI | Provisional |

[Maturity](docs/MATURITY.md) states what each package does and does not do. A
[reference container](docs/CONTAINERS.md) is available for evaluation.

## Try it

From a clone, with [uv](https://docs.astral.sh/uv/) installed:

```bash
uv sync --locked
uv run --locked python examples/minimal_capability.py
uv run --locked python examples/http_mcp.py
```

The first program calls one [minimal capability](examples/minimal_capability.py).
The second serves the [same capability](examples/http_mcp.py) over Python, HTTP
and MCP. The [example index](examples/README.md) links every runnable guide and
its tests.

## Find your way

| I need | Start here |
| --- | --- |
| Public imports and stability | [API policy](docs/PUBLIC_API.md) and [manifest](docs/public-api.json) |
| HTTP, MCP or an existing web framework | [HTTP](docs/HTTP_COMPOSITION.md), [MCP](docs/MCP_TOOLS.md) and [embedding](docs/EMBEDDING.md) guides |
| Signatures, in Spanish | [Reference manual](https://blandskron.github.io/agnara/) for the 1.0.4 API |
| Coding-agent resources | [llms.txt](llms.txt) and [machine index](docs/index.json) |
| Vision, principles and architecture | [Principles](PRINCIPLES.md) and [architecture](ARCHITECTURE.md) |
| What comes next, 2027 to 2030 | [Roadmap](ROADMAP.md) |
| Design decisions and open questions | [ADR index](docs/adr/README.md) and [RFC index](docs/rfc/README.md) |
| Benchmarks and regression limits | [Performance](PERFORMANCE.md) |
| Releases and changes | [Release guide](docs/releases/README.md) and [changelog](CHANGELOG.md) |
| Contributing | [Contribution guide](CONTRIBUTING.md), [quality gates](QUALITY_GATES.md) and [agent instructions](AGENTS.md) |
| Reporting a vulnerability | [Security policy](SECURITY.md) |

Apache-2.0. See [LICENSE](LICENSE).
