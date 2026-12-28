"""Bounded adversarial Hypothesis fuzzing for Http.websocket (ADR 0104)."""

from __future__ import annotations

import asyncio
import json
import math
from collections.abc import AsyncIterator
from typing import Any

from hypothesis import example, given
from hypothesis import strategies as st

from agnara import Agnara
from agnara.di import DIRegistry, Scope, provider
from agnara_http import Binding, BindingSource, Http, HttpDefinitionError

TRUSTED_ORIGIN = "https://app.example.com"
SECRET = "private-ws-fuzz-diagnostic"


class _Session:
    pass


def _build_ws_surface(*, max_frame_bytes: int = 256) -> tuple[Any, dict[str, int]]:
    counters = {"opens": 0, "closes": 0}
    registry = DIRegistry()

    @provider(scope=Scope.INVOCATION)
    async def provide_session() -> AsyncIterator[_Session]:
        counters["opens"] += 1
        try:
            yield _Session()
        finally:
            counters["closes"] += 1

    registry.bind(_Session, provide_session)
    app = Agnara("wsfuzz")

    @app.capability(streaming=True)
    async def stream(
        topic: str,
        count: int,
        client: str,
        session: str,
        dep: _Session,
    ) -> AsyncIterator[dict[str, Any]]:
        for i in range(max(0, min(count, 3))):
            yield {"topic": topic, "i": i, "client": client, "session": session}

    http = Http("public")
    http.websocket(
        "/ws/{topic}",
        stream,
        Binding("topic", BindingSource.PATH),
        Binding("count", BindingSource.QUERY),
        Binding("client", BindingSource.HEADER, wire_name="x-client"),
        Binding("session", BindingSource.COOKIE),
        allowed_origins=[TRUSTED_ORIGIN],
        max_frame_bytes=max_frame_bytes,
    )
    asgi = http.compile(app.compile(), dependencies=registry, request_timeout=1.0)
    return asgi, counters


_HEADER_BYTES = st.binary(min_size=0, max_size=32)
_HEADER_PAIR = st.tuples(
    st.one_of(
        st.just(b"origin"),
        st.just(b"Origin"),
        st.just(b"x-client"),
        st.just(b"cookie"),
        st.just(b"agnara-tracking-id"),
        _HEADER_BYTES,
    ),
    st.one_of(
        st.just(TRUSTED_ORIGIN.encode("ascii")),
        st.just(b"https://evil.example.com"),
        st.just(b"*"),
        _HEADER_BYTES,
    ),
)


@given(
    path=st.one_of(
        st.just("/ws/orders"),
        st.just("/ws/"),
        st.just("/unknown"),
        st.text(min_size=0, max_size=40),
    ),
    query=st.one_of(
        st.just(b"count=1"),
        st.just(b"count=bad"),
        st.binary(min_size=0, max_size=48),
    ),
    headers=st.lists(_HEADER_PAIR, min_size=0, max_size=8),
    connect_msg=st.one_of(
        st.just({"type": "websocket.connect"}),
        st.just({"type": "websocket.disconnect", "code": 1000}),
        st.just({"type": "websocket.receive", "text": "hi"}),
        st.just({}),
        st.just("not-a-mapping"),
        st.none(),
    ),
)
@example(
    path="/ws/orders",
    query=b"count=1",
    headers=[(b"origin", b"\xff\xfe"), (b"x-client", b"web"), (b"cookie", b"session=abc")],
    connect_msg={"type": "websocket.connect"},
)
@example(
    path="/ws/orders",
    query=b"count=1",
    headers=[(b"origin", b"https://app.example.com"), (b"origin", b"https://app.example.com")],
    connect_msg={"type": "websocket.connect"},
)
def test_adversarial_websocket_scopes_fail_closed_without_escaping(
    path: str,
    query: bytes,
    headers: list[tuple[bytes, bytes]],
    connect_msg: Any,
) -> None:
    asgi, counters = _build_ws_surface()
    sent: list[dict[str, Any]] = []
    incoming: asyncio.Queue[Any] = asyncio.Queue()
    incoming.put_nowait(connect_msg)

    async def send(msg: dict[str, Any]) -> None:
        sent.append(msg)

    async def run() -> None:
        before = set(asyncio.all_tasks())
        await asgi(
            {
                "type": "websocket",
                "asgi": {"version": "3.0"},
                "path": path,
                "query_string": query,
                "headers": headers,
            },
            incoming.get,
            send,
        )
        assert set(asyncio.all_tasks()) == before

    asyncio.run(run())
    assert counters["opens"] == counters["closes"]

    if isinstance(connect_msg, dict) and connect_msg.get("type") == "websocket.disconnect":
        assert sent == []
        assert counters["opens"] == 0
        return

    assert sent, "non-disconnect scope must emit at least a close frame"
    assert sent[-1]["type"] == "websocket.close"
    assert sent[-1]["code"] in {1000, 1008, 1011}

    origin_headers = [v for k, v in headers if k.lower() == b"origin"]
    if origin_headers != [TRUSTED_ORIGIN.encode("ascii")]:
        assert not any(m.get("type") == "websocket.accept" for m in sent)
        assert sent == [{"type": "websocket.close", "code": 1008}]
        assert counters["opens"] == 0


@given(
    origin=st.one_of(
        st.text(min_size=0, max_size=64),
        st.just(""),
        st.just("*"),
        st.just("https://*"),
        st.just("https://app.example.com/path"),
        st.just("https://app.example.com?q=1"),
        st.just("https://app.example.com#frag"),
        st.just("https://user:pass@app.example.com"),
        st.just("ftp://app.example.com"),
        st.just("https://app.example.com\r\n"),
        st.just("https://app.example.com\ud800"),
    )
)
@example(origin="")
@example(origin="*")
@example(origin="https://app.example.com/extra")
@example(origin="https://user@app.example.com")
@example(origin="https://app.example.com\ud800")
def test_adversarial_allowed_origins_normalization_fails_closed(origin: str) -> None:
    app = Agnara("ws_origin")

    @app.capability(streaming=True)
    async def feed() -> AsyncIterator[str]:
        yield "ok"

    http = Http()
    try:
        http.websocket("/ws", feed, allowed_origins=[origin])
        asgi = http.compile(app.compile())
    except HttpDefinitionError:
        return

    # Any origin that survived compile must reject a mismatched Origin header pre-accept.
    sent: list[dict[str, Any]] = []
    incoming: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
    incoming.put_nowait({"type": "websocket.connect"})

    async def send(msg: dict[str, Any]) -> None:
        sent.append(msg)

    asyncio.run(
        asgi(
            {
                "type": "websocket",
                "asgi": {"version": "3.0"},
                "path": "/ws",
                "query_string": b"",
                "headers": [(b"origin", b"https://evil.invalid")],
            },
            incoming.get,
            send,
        )
    )
    assert sent == [{"type": "websocket.close", "code": 1008}]


@given(
    first_unit=st.one_of(
        st.just("ok"),
        st.just(math.nan),
        st.just(math.inf),
        st.just("\ud800"),
        st.just("x" * 300),
        st.just(object()),
        st.integers(min_value=-10, max_value=10),
    ),
    second_unit=st.one_of(
        st.just("ok2"),
        st.just(math.nan),
        st.just("\udfff"),
        st.just("y" * 300),
        st.just(RuntimeError(SECRET)),
    ),
)
@example(first_unit="ok", second_unit="\ud800")
@example(first_unit=math.nan, second_unit="ok2")
@example(first_unit="ok", second_unit="y" * 300)
@example(first_unit="ok", second_unit=RuntimeError(SECRET))
def test_adversarial_websocket_units_redact_and_reject_unrepresentable_values(
    first_unit: Any,
    second_unit: Any,
) -> None:
    app = Agnara("ws_units")

    @app.capability(streaming=True)
    async def feed() -> AsyncIterator[Any]:
        yield first_unit
        if isinstance(second_unit, BaseException):
            raise second_unit
        yield second_unit

    http = Http()
    http.websocket("/ws", feed, allowed_origins=[TRUSTED_ORIGIN], max_frame_bytes=256)
    asgi = http.compile(app.compile())

    sent: list[dict[str, Any]] = []
    incoming: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
    incoming.put_nowait({"type": "websocket.connect"})

    async def send(msg: dict[str, Any]) -> None:
        sent.append(msg)

    asyncio.run(
        asgi(
            {
                "type": "websocket",
                "asgi": {"version": "3.0"},
                "path": "/ws",
                "query_string": b"",
                "headers": [(b"origin", TRUSTED_ORIGIN.encode("ascii"))],
            },
            incoming.get,
            send,
        )
    )

    assert sent[-1]["type"] == "websocket.close"
    assert sent[-1]["code"] in {1000, 1011}
    for msg in sent:
        if msg.get("type") == "websocket.send":
            text = msg["text"]
            assert isinstance(text, str)
            text.encode("utf-8")
            assert SECRET not in text
            parsed = json.loads(text)
            if parsed.get("type") == "unit":
                assert len(text.encode("utf-8")) <= 256


@given(
    inbound=st.one_of(
        st.just({"type": "websocket.receive", "text": "hello"}),
        st.just({"type": "websocket.receive", "bytes": b"\x00\x01"}),
        st.just({"type": "websocket.disconnect", "code": 1000}),
        st.just("raw-string"),
        st.none(),
    )
)
@example(inbound={"type": "websocket.receive", "text": "unexpected"})
@example(inbound="raw-string")
def test_adversarial_inbound_client_frames_cancel_cleanly(inbound: Any) -> None:
    counters = {"opens": 0, "closes": 0}
    registry = DIRegistry()

    @provider(scope=Scope.INVOCATION)
    async def provide_session() -> AsyncIterator[_Session]:
        counters["opens"] += 1
        try:
            yield _Session()
        finally:
            counters["closes"] += 1

    registry.bind(_Session, provide_session)
    app = Agnara("ws_inbound")
    unit_sent = asyncio.Event()

    @app.capability(streaming=True)
    async def slow(dep: _Session) -> AsyncIterator[str]:
        yield "first"
        await asyncio.Event().wait()
        yield "never"  # pragma: no cover

    http = Http()
    http.websocket("/ws", slow, allowed_origins=[TRUSTED_ORIGIN])
    asgi = http.compile(app.compile(), dependencies=registry, request_timeout=2.0)

    sent: list[dict[str, Any]] = []
    incoming: asyncio.Queue[Any] = asyncio.Queue()
    incoming.put_nowait({"type": "websocket.connect"})

    async def send(msg: dict[str, Any]) -> None:
        sent.append(msg)
        if msg.get("type") == "websocket.send":
            unit_sent.set()

    async def run() -> None:
        before = set(asyncio.all_tasks())
        task = asyncio.create_task(
            asgi(
                {
                    "type": "websocket",
                    "asgi": {"version": "3.0"},
                    "path": "/ws",
                    "query_string": b"",
                    "headers": [(b"origin", TRUSTED_ORIGIN.encode("ascii"))],
                },
                incoming.get,
                send,
            )
        )
        await unit_sent.wait()
        incoming.put_nowait(inbound)
        await task
        assert set(asyncio.all_tasks()) == before

    asyncio.run(run())
    assert counters["opens"] == counters["closes"] == 1
    if isinstance(inbound, dict) and inbound.get("type") == "websocket.disconnect":
        assert not any(m.get("type") == "websocket.close" for m in sent)
    else:
        assert sent[-1] == {"type": "websocket.close", "code": 1008}
