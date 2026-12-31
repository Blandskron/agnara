"""Every adapter must reject unservable plans before publishing a surface."""

import asyncio
from collections.abc import AsyncIterator

import pytest

from agnara import Agnara, CapabilityDefinition, CapabilityId, Principal
from agnara.di import DIContainer, DIRegistry
from agnara.execution import CapabilityInvoker, ExecutionContext, ExecutionPlan
from agnara_a2a import A2a, A2aAgentCard, A2aDefinitionError, build_a2a_app
from agnara_events import EventsDefinitionError, compile_inbound_event, declare_inbound_event
from agnara_http import Http, HttpDefinitionError
from agnara_mcp import (
    Mcp,
    McpToolDefinitionError,
    McpToolInvoker,
    build_mcp_server,
    project_mcp_tools,
)


def _bind(
    surface: str,
    app: Agnara,
    definition: CapabilityDefinition,
    plans: dict[CapabilityId, ExecutionPlan],
    container: DIContainer,
) -> None:
    if surface in ("json", "sse", "websocket"):
        http = Http()
        if surface == "json":
            http.get("/run", definition)
        elif surface == "sse":
            http.sse("/run", definition)
        else:
            http.websocket("/run", definition, allowed_origins=["https://client.example"])
        http.compile(app.compile())
        assert http.is_compiled
    elif surface == "events":
        subscription = declare_inbound_event(
            definition,
            subscription_id="shapes",
            event_type="example.run",
            principal=Principal("consumer"),
        )
        assert compile_inbound_event(subscription, plans).plan is plans[definition.id]
    elif surface == "a2a":
        a2a = A2a(app)
        a2a.skill(definition, id="run", name="Run", description="Run once", tags=("run",))
        build_a2a_app(
            a2a.compile(),
            plans.values(),
            container,
            card=A2aAgentCard(name="Shapes", description="Test agent", version="1"),
            url="https://agent.example/",
            principals=lambda scope: None,
            challenge="Bearer",
        )
    else:
        mcp = Mcp(app)
        mcp.tool(definition, name="run")
        tools = mcp.compile()
        if surface == "mcp-discovery":
            assert [tool.name for tool in project_mcp_tools(tools, plans.values())] == ["run"]
        elif surface == "mcp-invocation":
            assert McpToolInvoker(tools, plans.values(), container).tool_names == ("run",)
        else:
            assert surface == "mcp-server"
            build_mcp_server(tools, plans.values(), container, name="shapes", version="1")


@pytest.mark.parametrize(
    ("surface", "error"),
    [
        ("json", HttpDefinitionError),
        ("sse", HttpDefinitionError),
        ("websocket", HttpDefinitionError),
        ("mcp-discovery", McpToolDefinitionError),
        ("mcp-invocation", McpToolDefinitionError),
        ("mcp-server", McpToolDefinitionError),
        ("a2a", A2aDefinitionError),
        ("events", EventsDefinitionError),
    ],
)
@pytest.mark.parametrize(
    ("shape", "complete_error", "stream_error"),
    [
        ("complete", None, "streaming"),
        ("nested", "CapabilityInvoker", "streaming"),
        ("stream", "streaming", None),
        ("nested_stream", r"CapabilityInvoker|streaming", "CapabilityInvoker"),
    ],
)
def test_adapter_plan_shapes(surface, error, shape, complete_error, stream_error):
    app = Agnara("shapes")

    @app.capability(output=int)
    def complete(context: ExecutionContext) -> int:
        pytest.fail("startup ran a handler")

    @app.capability(output=int)
    async def nested(*, children: CapabilityInvoker) -> int:
        pytest.fail("startup ran a nested handler")

    @app.capability(output=int, streaming=True)
    async def stream(context: ExecutionContext) -> AsyncIterator[int]:
        yield 1

    @app.capability(output=int, streaming=True)
    async def nested_stream(children: CapabilityInvoker) -> AsyncIterator[int]:
        yield 1

    # Compile every shape in core. A valid exposure must still succeed with
    # unsupported, unexposed plans in the same application snapshot.
    capabilities = app.compile()
    registry = DIRegistry()
    plans = {d.id: ExecutionPlan.compile(d, registry) for d in capabilities.values()}
    definition = capabilities[f"shapes.{shape}"]
    container = DIContainer(registry)
    try:
        reason = stream_error if surface in ("sse", "websocket") else complete_error
        if reason is None:
            _bind(surface, app, definition, plans, container)
            return

        with pytest.raises(error, match=reason) as caught:
            _bind(surface, app, definition, plans, container)
        assert str(definition.id) in str(caught.value)
    finally:
        asyncio.run(container.aclose())
