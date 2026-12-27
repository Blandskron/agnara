"""Server-free HTTP WebSocket lifecycle demonstration using governed public APIs.

Run with ``uv run python examples/http_websocket.py``.
See docs/HTTP_COMPOSITION.md#websocket-example.
The ASGI peer below is an in-memory demonstration, not a network client.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any

from agnara import Agnara
from agnara.di import DIRegistry, Scope, provider
from agnara_http import Binding, BindingSource, Http

TRUSTED_ORIGIN = "https://app.example.com"


class StreamSession:
    """A local stand-in for an invocation-owned stream resource."""


async def run_case(mode: str, *, count: str = "2") -> dict[str, Any]:
    """Compile a fresh surface and own one lifespan and WebSocket connection."""
    lifecycle: list[str] = []

    @provider(scope=Scope.INVOCATION)
    async def provide_session() -> AsyncIterator[StreamSession]:
        lifecycle.append("provider.open")
        try:
            yield StreamSession()
        finally:
            lifecycle.append("provider.close")

    app = Agnara("streams")

    @app.capability(streaming=True, output=dict[str, int])
    async def rows(count: int, session: StreamSession) -> AsyncIterator[dict[str, int]]:
        # The resource is injected by type; no ASGI scope enters this handler.
        lifecycle.append("producer.open")
        try:
            if mode == "first_failure":
                raise RuntimeError("demo-private-diagnostic")
            for line in range(count):
                lifecycle.append(f"produce:{line}")
                yield {"line": line}
                if mode == "late_failure":
                    raise RuntimeError("demo-private-diagnostic")
                if mode == "disconnect":
                    # The peer disconnects after the first send. Its cancellation
                    # reaches this wait, so there is no timing sleep or prefetch.
                    await asyncio.Event().wait()
        finally:
            lifecycle.append("producer.close")

    @app.capability(streaming=True, output=dict[str, int], scopes=("streams:read",))
    async def protected(session: StreamSession) -> AsyncIterator[dict[str, int]]:
        lifecycle.append("protected.handler")
        yield {"line": 999}

    dependencies = DIRegistry()
    dependencies.bind(StreamSession, provide_session)
    http = Http("public")
    http.websocket(
        "/ws/rows",
        rows,
        Binding("count", BindingSource.QUERY),
        allowed_origins=[TRUSTED_ORIGIN],
        max_frame_bytes=1024,
    )
    http.websocket("/ws/protected", protected, allowed_origins=[TRUSTED_ORIGIN])
    asgi = http.compile(app.compile(), dependencies=dependencies, request_timeout=2)

    incoming: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
    incoming.put_nowait({"type": "websocket.connect"})
    events: list[dict[str, Any]] = []

    async def send(message: dict[str, Any]) -> None:
        events.append(message)
        if mode == "disconnect" and message.get("type") == "websocket.send":
            incoming.put_nowait({"type": "websocket.disconnect", "code": 1000})

    lifespan_in: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
    lifespan_out: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
    path = "/ws/protected" if mode == "denied" else "/ws/rows"
    origin = "https://evil.example.com" if mode == "untrusted_origin" else TRUSTED_ORIGIN

    # The task group joins lifespan on every exit, including failure/cancellation.
    async with asyncio.timeout(5), asyncio.TaskGroup() as owned:
        owned.create_task(asgi({"type": "lifespan"}, lifespan_in.get, lifespan_out.put))
        await lifespan_in.put({"type": "lifespan.startup"})
        startup = await lifespan_out.get()
        if startup["type"] != "lifespan.startup.complete":
            raise RuntimeError("example lifespan startup failed")
        try:
            await asgi(
                {
                    "type": "websocket",
                    "asgi": {"version": "3.0"},
                    "path": path,
                    "raw_path": path.encode("ascii"),
                    "query_string": f"count={count}".encode("ascii"),
                    "headers": [(b"origin", origin.encode("ascii"))],
                    "root_path": "",
                },
                incoming.get,
                send,
            )
        finally:
            await lifespan_in.put({"type": "lifespan.shutdown"})
            shutdown = await lifespan_out.get()
            if shutdown["type"] != "lifespan.shutdown.complete":
                raise RuntimeError("example lifespan shutdown failed")

    accepted = any(event.get("type") == "websocket.accept" for event in events)
    frames = [
        json.loads(event["text"]) for event in events if event.get("type") == "websocket.send"
    ]
    units = [frame["data"] for frame in frames if frame.get("type") == "unit"]
    terminal = next(
        (frame for frame in frames if frame.get("type") in {"terminal", "interrupted"}), None
    )
    close_code = next(
        (int(event["code"]) for event in events if event.get("type") == "websocket.close"),
        None,
    )
    return {
        "accepted": accepted,
        "units": units,
        "terminal": terminal,
        "close_code": close_code,
        "events": events,
        "lifecycle": lifecycle,
    }


async def demonstrate() -> dict[str, dict[str, Any]]:
    outcomes = {}
    for mode in (
        "completed",
        "untrusted_origin",
        "denied",
        "invalid_input",
        "first_failure",
        "late_failure",
        "disconnect",
    ):
        outcomes[mode] = await run_case(mode, count="bad" if mode == "invalid_input" else "2")
    return outcomes


def main() -> None:
    for name, result in asyncio.run(demonstrate()).items():
        terminal = result["terminal"]
        outcome = (
            terminal["outcome"]
            if terminal
            else ("disconnected" if result["accepted"] else "rejected")
        )
        closed = result["lifecycle"].count("provider.close")
        print(
            f"{name}: accepted={result['accepted']} units={len(result['units'])} "
            f"close={result['close_code']} outcome={outcome} closed={closed}"
        )


if __name__ == "__main__":
    main()
