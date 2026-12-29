# Agnara

Agnara is a Python 3.14+ capability runtime. Define a business operation
once, then call it from Python or expose it through HTTP and MCP. The
standard-library kernel compiles contracts, policies and dependencies before
invocation.

## Try Agnara 1.1.0 from source

This checkout contains the [1.1.0 release candidate](docs/releases/v1.1.0.md).
It adds provisional inbound CloudEvents and experimental WebSocket streaming.
Use conventional CPython 3.14 or 3.15. Free-threaded 3.15t is experimental.
See the [tested platforms](PERFORMANCE.md#python-315-support-review).

From the repository root with [uv](https://docs.astral.sh/uv/) installed, run

```bash
uv sync --locked
uv run --locked python examples/minimal_capability.py
```

## Install the latest stable release

In a separate virtual environment, install the version available on
[PyPI](https://pypi.org/project/agnara/).

```bash
python -m pip install --upgrade agnara
```

Check the [latest release notes](https://github.com/Blandskron/agnara/releases/latest)
before using features from this checkout. The [reference manual](index.html)
covers the [1.0.4 API](https://github.com/Blandskron/agnara/releases/tag/v1.0.4).

## Explore the examples

Run the [minimal capability](examples/minimal_capability.py) or see the
[same capability over Python, HTTP and MCP](examples/http_mcp.py). The
[example index](examples/README.md) links each runnable guide and its tests.
Use synchronized package versions when adding adapters.

| I need | Start here |
| --- | --- |
| Public imports and stability | [API policy](docs/PUBLIC_API.md) and [manifest](docs/public-api.json) |
| Supported surfaces and limits | [Maturity](docs/MATURITY.md) |
| Coding-agent resources | [llms.txt](llms.txt) and [machine index](docs/index.json) |
| Architecture and current work | [Architecture](ARCHITECTURE.md), [roadmap](ROADMAP.md) and [backlog](BACKLOG.md) |
| Design decisions and open questions | [ADR index](docs/adr/README.md) and [RFC index](docs/rfc/README.md) |
| Benchmarks and regression limits | [Performance](PERFORMANCE.md) |
| Contributing | [Contribution guide](CONTRIBUTING.md), [quality gates](QUALITY_GATES.md) and [agent instructions](AGENTS.md) |
| Reporting a vulnerability | [Security policy](SECURITY.md) |

Checkout changes are recorded in
[the changelog](CHANGELOG.md). To serve the manual with GitHub Pages, select
**Deploy from a branch → develop → /(root)** after the manual reaches `develop`.

Apache-2.0. See [LICENSE](LICENSE).
