# Discovering and calling MCP tools

Declare a capability once, select its MCP exposure explicitly, and invoke it
through an official SDK server built from its compiled plan. Discovery does
not grant authorization to execute a tool.

## Run the example

From the repository root with Python 3.14:

```bash
uv sync
uv run python examples/mcp_tools.py
```

The complete [example](../examples/mcp_tools.py) needs the workspace's pinned
`mcp==2.2.0` SDK. It connects the official `Client` to an in-process server and
uses no sockets, external service or credentials. Its output is:

```text
protocol: 2026-07-28
tools: ['catalog.total', 'catalog.broken']
valid: 30
invalid_input: invalid_input
forged_dependency: invalid_input
denied: forbidden
handler_failure: internal_failure
unknown_tool: protocol_error (-32602)
recovered: 10
effects: ['resource.open', 'total:3:10', 'resource.close', 'resource.open', 'broken.handler', 'resource.close', 'resource.open', 'total:1:10', 'resource.close']
```

The long final line is a local lifecycle record, not MCP output. Invalid,
forged, denied and unknown requests run before those effects and leave it empty.

## Compile the application and exposures

The example declares a public `total` capability, a scoped `private` capability
and a deliberately failing `broken` capability. `Ledger` is an invocation-owned
dependency with async generator teardown, not a caller argument.

The composition root selects MCP exposures, freezes capabilities and compiles
their execution plans. The server does not compile plans implicitly:

```python
from agnara.execution import ExecutionPlan
from agnara_mcp import Mcp, McpAuthorization, build_mcp_server

mcp = Mcp(app, surface="agents")
mcp.tool(total)
mcp.tool(private)
mcp.tool(broken)
capabilities = app.compile()
exposures = mcp.compile()
plans = [ExecutionPlan.compile(definition, dependencies) for definition in capabilities.values()]
server = build_mcp_server(
    exposures,
    plans,
    container,
    name="catalog-example",
    version="demo",
    authorization=McpAuthorization(exposures, reject_authenticated),
    timeout=2,
)
```

This excerpt uses the application, dependency registry, container and mapper
explicitly defined in the example. All Agnara imports use governed public
paths. MCP stays an adapter rather than the meaning of a capability.

Each tool must return a complete result without an injected
`CapabilityInvoker`. In the current checkout, `mcp.compile()` freezes tool
declarations. When binding those declarations to plans, `project_mcp_tools`,
`McpToolInvoker` and `build_mcp_server` raise `McpToolDefinitionError` for a
streaming handler or one that requests an invoker. This happens before the
SDK can list the tool. You can still pass the application's full plan set
when only a compatible subset is exposed.

## Inspect discovery and outcomes

The official client negotiates exactly the pinned MCP revision. The anonymous
list contains the two public tools in declaration order. `catalog.private`
requires `catalog:read`, so it is omitted; calling it by its known name still
returns `forbidden` before dependencies or the handler run.

Discovery returns detached, private, zero-TTL results without a next cursor.
The `total` input schema is a closed object containing `quantity` and optional
`unit_price`; `Ledger` is excluded. Omitting `unit_price` uses the compiled
Python default of 10. The adapter does not publish that default as a JSON Schema
`default` property. Supplying an argument called `ledger` is rejected as an
undeclared caller input.

Successful results have `is_error == False`, a `structured_content` result
envelope and equivalent JSON text. Invalid input, scope denial and handler
failure have `is_error == True` with caller-safe JSON code/message data.
Unexpected exception diagnostics are redacted; the fixture's synthetic
`demo-private-diagnostic` never reaches the caller.

An unknown name instead raises the SDK's `MCPError` with `INVALID_PARAMS`.
It is not a capability outcome because no tool exists to invoke. The example
catches this protocol error, then successfully calls a known tool. It also
calls that tool again after the deliberately failing handler, demonstrating
that these errors do not destroy the connection.

The declarations use `output=...`, which the core validates before successful
values leave execution. MCP `outputSchema` is still absent: core validation
and protocol schema publication are separate contracts. See ADR 0086.

## Own identity and lifecycle

This is an anonymous tutorial. Its mapper deliberately rejects every
authenticated identity instead of inventing authorization. It never sets a
verified-token ContextVar or treats tool arguments as a credential.

For an authenticated deployment, a host must verify tokens and configure its
trusted mapper from the adapter's credential-free `McpAuthenticatedIdentity`
facts to an Agnara `Principal`. The mapper must decide actor, subject and
delegation semantics explicitly. Neither this example nor the in-process
connection tests OAuth verification.

The `Client` async context manager owns its connection work. The application
closes `DIContainer` in `finally` after the client exits; invocation providers
already close after success or handler failure. A server invocation deadline
and an overall demonstration timeout bound the run. Tests assert that no task
survives it and that the script works from outside the checkout.

## Conformance evidence

This is Agnara-owned compatibility evidence against the official `mcp==2.2.0`
and `mcp-types==2.2.0` packages for MCP `2026-07-28`. It is not an official
certification or a claim of complete MCP support. Reproduce it on Python 3.14:

```bash
uv sync --locked
uv run pytest tests/mcp tests/architecture
```

CI collects these tests on Windows, Linux and macOS. They need neither network
services nor credentials.

### What each suite measures

`tests/mcp/test_sdk_conformance.py` compiles real capabilities, builds the
discovery-only and the invocable server and connects the official
`Client(..., mode="auto")`, which negotiates the pinned revision. Requests
traverse the official session, dispatcher and result validation. No adapter
handler is called directly. The in-process connection uses a direct dispatcher
pair, so it exercises no sockets, HTTP, stdio or JSON-RPC framing.

`tests/mcp/test_sdk_stdio.py` starts a child Python process and negotiates the
same revision over real stdin and stdout pipes. It lists and invokes a compiled
tool, checks that an unauthorized tool has no effect, cancels a blocked call
and verifies transport closure before singleton teardown. Agnara exposes the
compiled server. The application owns the subprocess and its transport.

`tests/mcp/test_sdk_session_bounds.py` is a dependency regression. It drives
the SDK's Streamable HTTP session manager in process to check finite limits,
refused openings, idle expiry and shutdown. It adds no legacy protocol support
and is not transport conformance.

### Coverage matrix

| Surface | Executable evidence in `tests/mcp/` | Limit |
| --- | --- | --- |
| Discovery | `test_sdk_conformance.py`, `test_discovery.py`: pinned revision, tools-only advertisement, server identity, private zero-TTL results | No legacy compatibility claim |
| Tool definitions | `test_schema_mapping.py`, `test_tool_projection.py`, `test_sdk_conformance.py` and cross-surface conformance: compiled inputs, closed schemas, stable names, invocable dataclass, enum and tuple shapes, and startup rejection of unrepresentable `bytes` graphs | No `outputSchema` publication, tool annotations or binary input extension |
| Pagination errors | `test_sdk_conformance.py`: empty, unissued and malformed cursors return `INVALID_PARAMS`, and discovery still works afterward | Complete startup snapshot, no pagination |
| Authorization isolation | `test_sdk_conformance.py`: concurrent anonymous, unscoped and scoped tasks share one client, and private lists change with each request identity | The test supplies the verified identity. OAuth verification is not tested |
| Authorization failures | `test_authorization.py`: immutable credential-free mapper input, fail-closed mapper errors and scope filtering | Discovery visibility does not authorize invocation |
| Tool invocation | `test_tool_invocation.py`, `test_sdk_conformance.py`: success, compiled defaults, invalid input, dependency lifecycle, redacted handler exceptions, unrepresentable values and concurrent calls | No progress, partial results or streaming |
| Invocation authorization | `test_tool_invocation.py`, `test_sdk_conformance.py`: core `ScopePolicy` enforces declared scopes before any effect, and forged runtime-owned parameters are refused | OAuth verification is supplied by the test |
| Invocation lifecycle | `test_tool_invocation.py`, `test_sdk_conformance.py`: a server deadline becomes a canonical `timeout`, client abandonment unwinds the handler, and the connection recovers | No resumable or long-running execution model |
| Unsupported calls | `test_sdk_conformance.py`: the discovery-only server answers tool, resource, prompt and task methods with `METHOD_NOT_FOUND`. The invocable server answers unknown names and task-augmented calls with `INVALID_PARAMS`, without handler effects | No resources, prompts or Tasks |
| Forged resumption | `test_sdk_conformance.py`: both servers refuse echoed state and an accepted confirmation form | Does not validate an MRTR security boundary, because no resumption path exists |
| Canonical interaction | `test_interaction_mapping.py`: a real pre-effect failure projects to official input-required models, with deterministic serialization and rejection of malformed details | One-way projection, no verifier-backed round trip |
| Canonical results | `test_result_projection.py` and cross-surface conformance: SDK-validated success and every failure category, detached JSON and text, rejection of malformed, cyclic or deep values, internal redaction and cancellation propagation | Projection only |
| Tasks and MRTR boundary | `test_task_boundary.py`: pinned SDK method inventory, carrier set, no task advertisement or exported resumption API | No state sealing, verification, replay store or Tasks extension |

### Not supported

Agnara does not support MCP resources, prompts, Tasks, MRTR resumption,
confirmation over MCP, progress, notifications, streaming, pagination,
`outputSchema` or tool annotations. It ships no HTTP or stdio hosting, OAuth
token verification or legacy protocol revision. A reconnect, a confirmation
form or caller-supplied state does not gain those semantics. A future surface
must extend the matrix with positive and negative evidence before it is
advertised, and the [roadmap](../ROADMAP.md) states which are planned.

The [package guide](../packages/agnara-mcp/README.md) owns the adapter
composition API. The pinned
[official SDK source](https://github.com/modelcontextprotocol/python-sdk/tree/v2.2.0)
is the protocol reference.
