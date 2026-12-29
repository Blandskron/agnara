"""An application decision changes after listing, without recompiling either surface."""

import asyncio
import json
from collections.abc import Iterator

from mcp_types import TextContent
from tests.conformance.test_transport_resource_lifecycle import (
    _http_call,
    _http_lifespan,
    _reject_authenticated,
)

from agnara import Agnara, CapabilityDefinition, CapabilityId, PolicyFailure, PolicySuccess
from agnara.di import DIContainer, DIRegistry, Scope, provider
from agnara.execution import (
    ExecutionContext,
    ExecutionPlan,
    Failure,
    Invocation,
    Success,
    invoke_result,
)
from agnara_http import Binding, BindingSource, Http
from agnara_mcp import Mcp, McpAuthorization, build_mcp_server
from mcp import Client


class _Session:
    pass


def test_outdated_listing_cannot_survive_a_policy_change() -> None:
    async def exercise():
        # One loop, sequential calls, no identity provider or live credential.
        enabled = True
        events = []

        class Availability:
            async def evaluate(self, context: ExecutionContext):
                events.append("check")
                return PolicySuccess() if enabled else PolicyFailure("unavailable")

        @provider(scope=Scope.INVOCATION)
        def acquire() -> Iterator[_Session]:
            events.append("open")
            try:
                yield _Session()
            finally:
                events.append("close")

        app = Agnara("catalog")

        def lookup(value: int, session: _Session) -> int:
            events.append("enter")
            return value

        app.capabilities.register(
            CapabilityDefinition(
                id=CapabilityId("catalog", "lookup"),
                handler=lookup,
                output=int,
                policies=(Availability(),),
            )
        )
        registry = DIRegistry()
        registry.bind(_Session, acquire)
        http = Http("public")
        http.post("/invoke", lookup, Binding("value", BindingSource.BODY))
        tools = Mcp(app)
        tools.tool(lookup)
        capabilities = app.compile()
        asgi = http.compile(capabilities, dependencies=registry)
        plan = ExecutionPlan.compile(capabilities["catalog.lookup"], registry)
        exposures = tools.compile()
        container = DIContainer(registry)
        try:
            server = build_mcp_server(
                exposures,
                [plan],
                container,
                name="policy-parity",
                version="fixture",
                authorization=McpAuthorization(exposures, _reject_authenticated),
            )
            async with (
                asyncio.timeout(10),
                _http_lifespan(asgi),
                Client(server, mode="auto") as client,
            ):
                listed = (await client.list_tools()).tools
                assert [tool.name for tool in listed] == ["catalog.lookup"]
                for available, value, expected in (
                    (True, 7, "ok"),
                    (True, "bad", "invalid_input"),
                    (False, 7, "forbidden"),
                    (False, "bad", "forbidden"),
                ):
                    enabled = available
                    events.clear()
                    args = {"value": value}
                    context = ExecutionContext(Invocation(plan.definition.id, args, {}), container)
                    direct = await invoke_result(plan, context)
                    response = await _http_call(asgi, value)
                    result = await client.call_tool(listed[0].name, args)
                    assert len(result.content) == 1 and isinstance(result.content[0], TextContent)
                    payload = json.loads(result.content[0].text)
                    assert response.code == expected
                    if expected == "ok":
                        assert direct == Success(7)
                        assert not result.is_error and response.value == payload["result"] == 7
                        assert events == ["check", "open", "enter", "close"] * 3
                    else:
                        assert isinstance(direct, Failure) and direct.code.value == expected
                        assert result.is_error and payload["code"] == expected
                        assert events == ["check"] * 3
        finally:
            await container.aclose()
        assert asyncio.all_tasks() == {asyncio.current_task()}

    asyncio.run(exercise())
