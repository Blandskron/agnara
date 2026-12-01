"""ASGI 3.0 WebSocket streaming projection conformance and loopback tests (ADR 0104).

Covers compile-time validation, fail-closed Origin verification, pre-accept
policy/input/first-pull refusal, UTF-8 JSON framing, redaction, oversize
refusal, zero-prefetch backpressure, disconnect and unexpected-frame
cancellation, monotonic deadlines across pulls and sends, concurrent DI
isolation, OpenAPI/discovery separation, and RFC 6455 TCP loopback evidence.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import logging
import os
import struct
from collections.abc import AsyncIterator
from typing import Any

import pytest

from agnara import Agnara
from agnara.di import DIRegistry, Scope, provider
from agnara_http import Binding, BindingSource, Http, HttpDefinitionError, OpenApiInfo
from agnara_http._asgi import _UnsupportedScopeError


class _Res(str):
    pass


class _Shared(str):
    pass


class _Inv(int):
    pass


TRUSTED_ORIGIN = "https://app.example.com"
_WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


class _WSPeer:
    """In-memory ASGI 3.0 WebSocket peer with controllable receive and send."""

    def __init__(
        self,
        *,
        hold_send_at: int | None = None,
        stall_send_at: int | None = None,
    ) -> None:
        self.sent: list[dict[str, Any]] = []
        self._incoming: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        self._incoming.put_nowait({"type": "websocket.connect"})
        self._hold_send_at = hold_send_at
        self._stall_send_at = stall_send_at
        self._send_count = 0
        self.send_entered = asyncio.Event()
        self.release_send = asyncio.Event()

    async def receive(self) -> dict[str, Any]:
        return await self._incoming.get()

    async def send(self, message: dict[str, Any]) -> None:
        if message.get("type") == "websocket.send":
            self._send_count += 1
            if self._hold_send_at is not None and self._send_count == self._hold_send_at:
                self.send_entered.set()
                await self.release_send.wait()
            if self._stall_send_at is not None and self._send_count == self._stall_send_at:
                self.send_entered.set()
                await asyncio.Future()
        self.sent.append(message)

    def push(self, message: dict[str, Any]) -> None:
        self._incoming.put_nowait(message)

    def frames(self) -> list[dict[str, Any]]:
        return [json.loads(msg["text"]) for msg in self.sent if msg.get("type") == "websocket.send"]

    def close_codes(self) -> list[int]:
        return [int(msg["code"]) for msg in self.sent if msg.get("type") == "websocket.close"]


def _ws_scope(
    path: str,
    *,
    origin: str | None = TRUSTED_ORIGIN,
    query: bytes = b"",
    extra_headers: tuple[tuple[bytes, bytes], ...] = (),
) -> dict[str, Any]:
    headers: list[tuple[bytes, bytes]] = []
    if origin is not None:
        headers.append((b"origin", origin.encode("ascii")))
    headers.extend(extra_headers)
    return {
        "type": "websocket",
        "asgi": {"version": "3.0"},
        "path": path,
        "query_string": query,
        "headers": headers,
    }


def _http_scope(method: str, path: str) -> dict[str, Any]:
    return {
        "type": "http",
        "asgi": {"version": "3.0"},
        "method": method,
        "path": path,
        "query_string": b"",
        "headers": [],
    }


# ---------------------------------------------------------------------------
# Compile-time validation (ADR 0104 D1, D2, D3, D4)
# ---------------------------------------------------------------------------


def test_compile_rejects_invalid_allowed_origins() -> None:
    app = Agnara("ws")

    @app.capability(streaming=True)
    async def feed() -> AsyncIterator[int]:
        yield 1

    compiled = app.compile()

    for bad_origins in (
        (),
        TRUSTED_ORIGIN,  # str instead of sequence
        ("*",),
        ("https://*.example.com",),
        ("ftp://example.com",),
        ("https://example.com/path",),
        ("https://example.com?q=1",),
        ("https://user:pass@example.com",),
        (" https://example.com",),
        ("https://exämple.com",),
    ):
        http = Http()
        with pytest.raises(HttpDefinitionError):
            http.websocket("/ws", feed, allowed_origins=bad_origins)  # type: ignore[arg-type]

    # Valid normalized origins compile cleanly.
    http_ok = Http()
    http_ok.websocket("/ws", feed, allowed_origins=["HTTPS://App.Example.COM:8443"])
    asgi = http_ok.compile(compiled)
    assert len(http_ok) == 1
    assert asgi is not None


def test_compile_rejects_non_streaming_and_body_bindings_and_bad_limits() -> None:
    app = Agnara("ws")

    @app.capability
    def not_streaming() -> str:
        return "ok"

    @app.capability(streaming=True)
    async def with_input(payload: str) -> AsyncIterator[str]:
        yield payload

    compiled = app.compile()

    http_non_stream = Http()
    http_non_stream.websocket("/ws", not_streaming, allowed_origins=[TRUSTED_ORIGIN])
    with pytest.raises(HttpDefinitionError, match="not declared streaming"):
        http_non_stream.compile(compiled)

    for source in (BindingSource.BODY, BindingSource.FORM, BindingSource.UPLOAD):
        http_body = Http()
        http_body.websocket(
            "/ws",
            with_input,
            Binding("payload", source),
            allowed_origins=[TRUSTED_ORIGIN],
        )
        with pytest.raises(HttpDefinitionError, match="reads no HTTP request body"):
            http_body.compile(compiled)

    for bad_limit in (0, -1, True):
        http_lim = Http()
        with pytest.raises(HttpDefinitionError):
            http_lim.websocket(
                "/ws",
                with_input,
                Binding("payload", BindingSource.QUERY),
                allowed_origins=[TRUSTED_ORIGIN],
                max_frame_bytes=bad_limit,
            )


def test_compile_rejects_post_compile_websocket_and_duplicate_paths() -> None:
    app = Agnara("ws")

    @app.capability(streaming=True)
    async def feed() -> AsyncIterator[int]:
        yield 1

    compiled = app.compile()
    http = Http()
    http.websocket("/ws", feed, allowed_origins=[TRUSTED_ORIGIN])
    http.compile(compiled)

    with pytest.raises(HttpDefinitionError, match=r"after .* compiled"):
        http.websocket("/ws2", feed, allowed_origins=[TRUSTED_ORIGIN])

    http_dup = Http()
    http_dup.websocket("/ws", feed, allowed_origins=[TRUSTED_ORIGIN])
    http_dup.websocket("/ws", feed, allowed_origins=[TRUSTED_ORIGIN])
    with pytest.raises(HttpDefinitionError):
        http_dup.compile(compiled)


@pytest.mark.anyio
async def test_app_without_websocket_refuses_websocket_scope() -> None:
    app = Agnara("ws")

    @app.capability
    def ping() -> str:
        return "pong"

    http = Http()
    http.get("/ping", ping)
    asgi = http.compile(app.compile())

    peer = _WSPeer()
    with pytest.raises(_UnsupportedScopeError):
        await asgi(_ws_scope("/ping"), peer.receive, peer.send)


@pytest.mark.anyio
async def test_http_and_websocket_routes_coexist_on_same_path() -> None:
    app = Agnara("ws")

    @app.capability
    def status() -> str:
        return "ok"

    @app.capability(streaming=True)
    async def feed() -> AsyncIterator[int]:
        yield 1

    http = Http()
    http.get("/events", status)
    http.websocket("/events", feed, allowed_origins=[TRUSTED_ORIGIN])
    asgi = http.compile(app.compile())

    # HTTP GET serves the HTTP capability.
    http_sent: list[dict[str, Any]] = []

    async def http_recv() -> dict[str, Any]:
        return {"type": "http.request", "body": b"", "more_body": False}

    async def http_send(msg: dict[str, Any]) -> None:
        http_sent.append(msg)

    await asgi(_http_scope("GET", "/events"), http_recv, http_send)
    assert http_sent[0]["status"] == 200

    # WebSocket scope on the same path serves the streaming capability.
    peer = _WSPeer()
    await asgi(_ws_scope("/events"), peer.receive, peer.send)
    assert peer.frames() == [
        {"type": "unit", "data": 1},
        {"type": "terminal", "outcome": "completed", "units": 1},
    ]
    assert peer.close_codes() == [1000]


# ---------------------------------------------------------------------------
# Pre-accept security & refusal (ADR 0104 D2, D3, D4)
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_origin_missing_untrusted_or_duplicate_closes_pre_accept_before_di() -> None:
    opens = 0
    registry = DIRegistry()

    @provider(scope=Scope.INVOCATION)
    def resource() -> _Res:
        nonlocal opens
        opens += 1
        return _Res("r")

    registry.bind(_Res, resource)

    app = Agnara("ws")

    @app.capability(streaming=True)
    async def feed(res: _Res) -> AsyncIterator[str]:
        yield str(res)

    http = Http()
    http.websocket("/ws", feed, allowed_origins=[TRUSTED_ORIGIN])
    asgi = http.compile(app.compile(), dependencies=registry)

    for scope in (
        _ws_scope("/ws", origin=None),
        _ws_scope("/ws", origin="https://evil.example.com"),
        _ws_scope(
            "/ws",
            origin=TRUSTED_ORIGIN,
            extra_headers=((b"origin", TRUSTED_ORIGIN.encode("ascii")),),
        ),
        _ws_scope("/unknown"),
    ):
        peer = _WSPeer()
        await asgi(scope, peer.receive, peer.send)
        assert peer.sent == [{"type": "websocket.close", "code": 1008}]

    assert opens == 0


@pytest.mark.anyio
async def test_pre_accept_policy_denial_and_invalid_input_open_zero_di() -> None:
    opens = 0
    registry = DIRegistry()

    @provider(scope=Scope.INVOCATION)
    def resource() -> _Res:
        nonlocal opens
        opens += 1
        return _Res("r")

    registry.bind(_Res, resource)

    app = Agnara("ws")

    @app.capability(streaming=True, scopes=("admin",))
    async def secret_feed(res: _Res) -> AsyncIterator[str]:
        yield str(res)

    @app.capability(streaming=True)
    async def typed_feed(count: int, res: _Res) -> AsyncIterator[int]:
        for i in range(count):
            yield i

    http = Http()
    http.websocket("/secret", secret_feed, allowed_origins=[TRUSTED_ORIGIN])
    http.websocket(
        "/typed",
        typed_feed,
        Binding("count", BindingSource.QUERY),
        allowed_origins=[TRUSTED_ORIGIN],
    )
    asgi = http.compile(app.compile(), dependencies=registry)

    peer_policy = _WSPeer()
    await asgi(_ws_scope("/secret"), peer_policy.receive, peer_policy.send)
    assert peer_policy.sent == [{"type": "websocket.close", "code": 1008}]

    peer_bad_input = _WSPeer()
    await asgi(
        _ws_scope("/typed", query=b"count=not-an-int"),
        peer_bad_input.receive,
        peer_bad_input.send,
    )
    assert peer_bad_input.sent == [{"type": "websocket.close", "code": 1008}]

    assert opens == 0


@pytest.mark.anyio
async def test_pre_accept_first_pull_failure_and_oversize_never_accept(
    caplog: pytest.LogCaptureFixture,
) -> None:
    app = Agnara("ws")

    @app.capability(streaming=True)
    async def boom_first() -> AsyncIterator[str]:
        raise RuntimeError("SECRET_PRE_ACCEPT_TOKEN")
        yield "never"  # pragma: no cover

    @app.capability(streaming=True)
    async def huge_first() -> AsyncIterator[str]:
        yield "SECRET_OVERSIZE_" + ("x" * 200)

    http = Http()
    http.websocket("/boom", boom_first, allowed_origins=[TRUSTED_ORIGIN])
    http.websocket("/huge", huge_first, allowed_origins=[TRUSTED_ORIGIN], max_frame_bytes=64)
    asgi = http.compile(app.compile())

    with caplog.at_level(logging.ERROR, logger="agnara_http"):
        peer_boom = _WSPeer()
        await asgi(_ws_scope("/boom"), peer_boom.receive, peer_boom.send)
        assert peer_boom.sent == [{"type": "websocket.close", "code": 1011}]

        peer_huge = _WSPeer()
        await asgi(_ws_scope("/huge"), peer_huge.receive, peer_huge.send)
        assert peer_huge.sent == [{"type": "websocket.close", "code": 1011}]

    assert "SECRET_PRE_ACCEPT_TOKEN" not in caplog.text
    assert "SECRET_OVERSIZE_" not in caplog.text


# ---------------------------------------------------------------------------
# Wire contract, bindings, redaction & subprotocol refusal (D3, D4, D7)
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_empty_and_multi_unit_streams_with_all_handshake_bindings() -> None:
    app = Agnara("ws")

    @app.capability(streaming=True)
    async def empty_stream() -> AsyncIterator[int]:
        if False:
            yield 0  # pragma: no cover

    @app.capability(streaming=True)
    async def bound_stream(
        topic: str,
        limit: int,
        client: str,
        session: str,
    ) -> AsyncIterator[dict[str, Any]]:
        for index in range(limit):
            yield {"topic": topic, "index": index, "client": client, "session": session}

    http = Http()
    http.websocket("/empty", empty_stream, allowed_origins=[TRUSTED_ORIGIN])
    http.websocket(
        "/topics/{topic}",
        bound_stream,
        Binding("topic", BindingSource.PATH),
        Binding("limit", BindingSource.QUERY),
        Binding("client", BindingSource.HEADER, wire_name="X-Client"),
        Binding("session", BindingSource.COOKIE, wire_name="sid"),
        allowed_origins=[TRUSTED_ORIGIN],
    )
    asgi = http.compile(app.compile())

    # Empty stream + ignored client subprotocol header (ADR 0104 D7).
    peer_empty = _WSPeer()
    await asgi(
        _ws_scope(
            "/empty",
            extra_headers=((b"sec-websocket-protocol", b"chat, superchat"),),
        ),
        peer_empty.receive,
        peer_empty.send,
    )
    assert peer_empty.sent[0] == {"type": "websocket.accept"}
    assert "subprotocol" not in peer_empty.sent[0]
    assert peer_empty.frames() == [{"type": "terminal", "outcome": "completed", "units": 0}]
    assert peer_empty.close_codes() == [1000]

    # Multi-unit stream with PATH, QUERY, HEADER and COOKIE bindings.
    peer = _WSPeer()
    await asgi(
        _ws_scope(
            "/topics/orders",
            query=b"limit=2",
            extra_headers=((b"x-client", b"web"), (b"cookie", b"sid=abc123")),
        ),
        peer.receive,
        peer.send,
    )
    assert peer.frames() == [
        {
            "type": "unit",
            "data": {"client": "web", "index": 0, "session": "abc123", "topic": "orders"},
        },
        {
            "type": "unit",
            "data": {"client": "web", "index": 1, "session": "abc123", "topic": "orders"},
        },
        {"type": "terminal", "outcome": "completed", "units": 2},
    ]
    assert peer.close_codes() == [1000]


@pytest.mark.anyio
async def test_post_output_failure_and_oversize_redact_and_close_1011(
    caplog: pytest.LogCaptureFixture,
) -> None:
    app = Agnara("ws")

    @app.capability(streaming=True)
    async def mid_boom() -> AsyncIterator[str]:
        yield "ok-1"
        raise RuntimeError("SECRET_MID_STREAM_EXCEPTION")

    @app.capability(streaming=True)
    async def mid_huge() -> AsyncIterator[str]:
        yield "ok-1"
        yield "SECRET_LATE_OVERSIZE_" + ("z" * 200)

    http = Http()
    http.websocket("/mid-boom", mid_boom, allowed_origins=[TRUSTED_ORIGIN])
    http.websocket("/mid-huge", mid_huge, allowed_origins=[TRUSTED_ORIGIN], max_frame_bytes=64)
    asgi = http.compile(app.compile())

    with caplog.at_level(logging.ERROR, logger="agnara_http"):
        peer_boom = _WSPeer()
        await asgi(_ws_scope("/mid-boom"), peer_boom.receive, peer_boom.send)
        assert peer_boom.frames() == [
            {"type": "unit", "data": "ok-1"},
            {
                "type": "interrupted",
                "outcome": "interrupted",
                "units": 1,
                "error": {"code": "internal_failure", "message": "capability invocation failed"},
            },
        ]
        assert peer_boom.close_codes() == [1011]

        peer_huge = _WSPeer()
        await asgi(_ws_scope("/mid-huge"), peer_huge.receive, peer_huge.send)
        assert peer_huge.frames() == [
            {"type": "unit", "data": "ok-1"},
            {
                "type": "interrupted",
                "outcome": "interrupted",
                "units": 1,
                "error": {"code": "internal_failure", "message": "capability invocation failed"},
            },
        ]
        assert peer_huge.close_codes() == [1011]

    assert "SECRET_MID_STREAM_EXCEPTION" not in caplog.text
    assert "SECRET_LATE_OVERSIZE_" not in caplog.text


# ---------------------------------------------------------------------------
# Backpressure, disconnect, unexpected client frame & deadlines (D5, D6)
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_zero_prefetch_backpressure_and_disconnect_cancels_producer() -> None:
    unit2_entered = asyncio.Event()
    producer_cancelled = False
    di_closed = 0

    registry = DIRegistry()

    @provider(scope=Scope.INVOCATION)
    async def inv_resource() -> AsyncIterator[_Res]:
        nonlocal di_closed
        try:
            yield _Res("r")
        finally:
            di_closed += 1

    registry.bind(_Res, inv_resource)

    app = Agnara("ws")

    @app.capability(streaming=True)
    async def slow_stream(res: _Res) -> AsyncIterator[str]:
        nonlocal producer_cancelled
        try:
            yield f"{res}-1"
            unit2_entered.set()
            await asyncio.Future()
            yield f"{res}-2"  # pragma: no cover
        except asyncio.CancelledError:
            producer_cancelled = True
            raise

    http = Http()
    http.websocket("/ws", slow_stream, allowed_origins=[TRUSTED_ORIGIN])
    asgi = http.compile(app.compile(), dependencies=registry)

    before_tasks = set(asyncio.all_tasks())
    peer = _WSPeer(hold_send_at=1)
    server_task = asyncio.create_task(asgi(_ws_scope("/ws"), peer.receive, peer.send))

    # Unit 1 is blocked inside send -> producer MUST NOT have entered unit 2.
    await peer.send_entered.wait()
    await asyncio.sleep(0)
    assert not unit2_entered.is_set()

    # Release unit 1 send -> producer enters unit 2 and suspends.
    peer.release_send.set()
    await unit2_entered.wait()

    # Peer disconnects -> suspended producer is cancelled and DI torn down.
    peer.push({"type": "websocket.disconnect", "code": 1001})
    await server_task

    assert producer_cancelled is True
    assert di_closed == 1
    assert set(asyncio.all_tasks()) == before_tasks


@pytest.mark.anyio
async def test_unexpected_client_frame_cancels_producer_and_closes_1008() -> None:
    producer_suspended = asyncio.Event()
    producer_cancelled = False

    app = Agnara("ws")

    @app.capability(streaming=True)
    async def waiting() -> AsyncIterator[int]:
        nonlocal producer_cancelled
        try:
            yield 1
            producer_suspended.set()
            await asyncio.Future()
        except asyncio.CancelledError:
            producer_cancelled = True
            raise

    http = Http()
    http.websocket("/ws", waiting, allowed_origins=[TRUSTED_ORIGIN])
    asgi = http.compile(app.compile())

    before_tasks = set(asyncio.all_tasks())
    peer = _WSPeer()
    server_task = asyncio.create_task(asgi(_ws_scope("/ws"), peer.receive, peer.send))

    await producer_suspended.wait()
    peer.push({"type": "websocket.receive", "text": "unexpected"})
    await server_task

    assert producer_cancelled is True
    assert peer.close_codes() == [1008]
    assert set(asyncio.all_tasks()) == before_tasks


@pytest.mark.anyio
async def test_monotonic_deadline_bounds_both_pull_and_stalled_send() -> None:
    app = Agnara("ws")

    @app.capability(streaming=True)
    async def slow_pull() -> AsyncIterator[int]:
        yield 1
        await asyncio.sleep(5.0)
        yield 2  # pragma: no cover

    @app.capability(streaming=True)
    async def fast_units() -> AsyncIterator[int]:
        yield 1
        yield 2

    http = Http()
    http.websocket("/slow-pull", slow_pull, allowed_origins=[TRUSTED_ORIGIN])
    http.websocket("/fast", fast_units, allowed_origins=[TRUSTED_ORIGIN])
    asgi = http.compile(app.compile(), request_timeout=0.05)

    # 1. Timeout during producer pull.
    peer_pull = _WSPeer()
    await asgi(_ws_scope("/slow-pull"), peer_pull.receive, peer_pull.send)
    assert peer_pull.frames() == [
        {"type": "unit", "data": 1},
        {
            "type": "interrupted",
            "outcome": "timed_out",
            "units": 1,
            "error": {"code": "timeout", "message": "invocation deadline exceeded"},
        },
    ]
    assert peer_pull.close_codes() == [1011]

    # 2. Timeout during stalled outbound websocket.send.
    peer_send = _WSPeer(stall_send_at=2)
    await asgi(_ws_scope("/fast"), peer_send.receive, peer_send.send)
    assert peer_send.frames()[-1]["type"] == "interrupted"
    assert peer_send.frames()[-1]["outcome"] == "timed_out"
    assert peer_send.frames()[-1]["units"] == 1
    assert peer_send.close_codes() == [1011]


@pytest.mark.anyio
async def test_concurrent_streams_isolate_invocation_di_and_preserve_singleton() -> None:
    singleton_closed = False
    inv_counter = 0
    inv_closed: list[int] = []

    registry = DIRegistry()

    @provider(scope=Scope.SINGLETON)
    async def singleton_dep() -> AsyncIterator[_Shared]:
        nonlocal singleton_closed
        try:
            yield _Shared("shared-singleton")
        finally:
            singleton_closed = True

    @provider(scope=Scope.INVOCATION)
    async def invocation_dep() -> AsyncIterator[_Inv]:
        nonlocal inv_counter
        inv_counter += 1
        token = _Inv(inv_counter)
        try:
            yield token
        finally:
            inv_closed.append(token)

    registry.bind(_Shared, singleton_dep)
    registry.bind(_Inv, invocation_dep)

    app = Agnara("ws")

    @app.capability(streaming=True)
    async def isolated(
        shared: _Shared,
        inv: _Inv,
    ) -> AsyncIterator[dict[str, Any]]:
        yield {"shared": shared, "inv": inv}
        await asyncio.sleep(0.01)
        yield {"shared": shared, "inv": inv, "done": True}

    http = Http()
    http.websocket("/ws", isolated, allowed_origins=[TRUSTED_ORIGIN])
    asgi = http.compile(app.compile(), dependencies=registry)

    before_tasks = set(asyncio.all_tasks())
    peer1 = _WSPeer()
    peer2 = _WSPeer()
    await asyncio.gather(
        asgi(_ws_scope("/ws"), peer1.receive, peer1.send),
        asgi(_ws_scope("/ws"), peer2.receive, peer2.send),
    )

    assert {peer1.frames()[0]["data"]["inv"], peer2.frames()[0]["data"]["inv"]} == {1, 2}
    assert sorted(inv_closed) == [1, 2]
    assert singleton_closed is False

    # Lifespan shutdown closes the shared singleton cleanly.
    life_in: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
    life_out: list[dict[str, Any]] = []

    async def life_send(message: dict[str, Any]) -> None:
        life_out.append(message)

    life_in.put_nowait({"type": "lifespan.startup"})
    life_in.put_nowait({"type": "lifespan.shutdown"})
    await asgi({"type": "lifespan"}, life_in.get, life_send)
    assert [m["type"] for m in life_out] == [
        "lifespan.startup.complete",
        "lifespan.shutdown.complete",
    ]
    assert singleton_closed is True
    assert set(asyncio.all_tasks()) == before_tasks


# ---------------------------------------------------------------------------
# Discovery & OpenAPI separation (ADR 0104 D8)
# ---------------------------------------------------------------------------


def test_discovery_metadata_is_neutral_and_openapi_excludes_websockets() -> None:
    app = Agnara("ws")

    @app.capability(streaming=True)
    async def stream(topic: str) -> AsyncIterator[str]:
        yield topic

    http = Http("public")
    http.websocket(
        "/stream/{topic}",
        stream,
        Binding("topic", BindingSource.PATH),
        allowed_origins=["https://secret-origin.internal"],
    )
    asgi = http.compile(app.compile(), openapi=OpenApiInfo("WS Demo", "1.0"))

    records = asgi.exposures.exposures
    assert len(records) == 1
    record = records[0]
    assert record.id.name == "WEBSOCKET /stream/{topic}"
    assert json.loads(record.detail) == {"transport": "websocket", "path": "/stream/{topic}"}
    assert "secret-origin.internal" not in repr(record)

    document = asgi.openapi()
    assert document["paths"] == {}


# ---------------------------------------------------------------------------
# Real RFC 6455 TCP loopback verification (ADR 0104 D9)
# ---------------------------------------------------------------------------


def _ws_accept_key(key: str) -> str:
    digest = hashlib.sha1((key + _WS_GUID).encode("ascii")).digest()
    return base64.b64encode(digest).decode("ascii")


def _encode_server_frame(opcode: int, payload: bytes) -> bytes:
    header = bytearray([0x80 | opcode])
    length = len(payload)
    if length < 126:
        header.append(length)
    elif length < 65536:
        header.append(126)
        header.extend(struct.pack("!H", length))
    else:  # pragma: no cover
        header.append(127)
        header.extend(struct.pack("!Q", length))
    return bytes(header) + payload


async def _read_server_frame(reader: asyncio.StreamReader) -> tuple[int, bytes]:
    first, second = await reader.readexactly(2)
    opcode = first & 0x0F
    length = second & 0x7F
    if length == 126:
        length = struct.unpack("!H", await reader.readexactly(2))[0]
    elif length == 127:  # pragma: no cover
        length = struct.unpack("!Q", await reader.readexactly(8))[0]
    payload = await reader.readexactly(length)
    return opcode, payload


@pytest.mark.anyio
async def test_rfc6455_tcp_loopback_origin_framing_and_abrupt_drop() -> None:
    producer_cancelled = asyncio.Event()
    producer_suspended = asyncio.Event()

    app = Agnara("ws")

    @app.capability(streaming=True)
    async def numbers() -> AsyncIterator[int]:
        yield 10
        yield 20

    @app.capability(streaming=True)
    async def hanging() -> AsyncIterator[int]:
        try:
            yield 1
            producer_suspended.set()
            await asyncio.Future()
        except asyncio.CancelledError:
            producer_cancelled.set()
            raise

    http = Http()
    http.websocket("/numbers", numbers, allowed_origins=[TRUSTED_ORIGIN])
    http.websocket("/hang", hanging, allowed_origins=[TRUSTED_ORIGIN])
    asgi = http.compile(app.compile())

    async def handle_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            raw_head = await reader.readuntil(b"\r\n\r\n")
            lines = raw_head.decode("latin-1").split("\r\n")
            target = lines[0].split(" ")[1]
            path, _, qs = target.partition("?")
            headers: list[tuple[bytes, bytes]] = []
            ws_key = ""
            for line in lines[1:]:
                if ":" in line:
                    k, v = line.split(":", 1)
                    k_b = k.strip().lower().encode("latin-1")
                    v_b = v.strip().encode("latin-1")
                    headers.append((k_b, v_b))
                    if k_b == b"sec-websocket-key":
                        ws_key = v.strip()

            accepted = False
            sent_connect = False

            async def receive() -> dict[str, Any]:
                nonlocal sent_connect
                if not sent_connect:
                    sent_connect = True
                    return {"type": "websocket.connect"}
                data = await reader.read(1024)
                if not data:
                    return {"type": "websocket.disconnect", "code": 1006}
                return {"type": "websocket.disconnect", "code": 1000}

            async def send(message: dict[str, Any]) -> None:
                nonlocal accepted
                msg_type = message["type"]
                if msg_type == "websocket.accept":
                    accepted = True
                    resp = (
                        "HTTP/1.1 101 Switching Protocols\r\n"
                        "Upgrade: websocket\r\n"
                        "Connection: Upgrade\r\n"
                        f"Sec-WebSocket-Accept: {_ws_accept_key(ws_key)}\r\n\r\n"
                    )
                    writer.write(resp.encode("ascii"))
                    await writer.drain()
                elif msg_type == "websocket.send":
                    writer.write(_encode_server_frame(0x1, message["text"].encode("utf-8")))
                    await writer.drain()
                elif msg_type == "websocket.close":
                    if not accepted:
                        writer.write(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n")
                    else:
                        writer.write(
                            _encode_server_frame(0x8, struct.pack("!H", int(message["code"])))
                        )
                    await writer.drain()

            scope = {
                "type": "websocket",
                "asgi": {"version": "3.0"},
                "path": path,
                "query_string": qs.encode("latin-1"),
                "headers": headers,
            }
            await asgi(scope, receive, send)
        finally:
            writer.close()
            await writer.wait_closed()

    server = await asyncio.start_server(handle_client, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]

    async def handshake(
        path: str, origin: str
    ) -> tuple[str, asyncio.StreamReader, asyncio.StreamWriter]:
        r, w = await asyncio.open_connection("127.0.0.1", port)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        req = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: 127.0.0.1:{port}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n"
            f"Origin: {origin}\r\n\r\n"
        )
        w.write(req.encode("ascii"))
        await w.drain()
        head = (await r.readuntil(b"\r\n\r\n")).decode("latin-1")
        return head.splitlines()[0], r, w

    try:
        # 1. Untrusted Origin -> HTTP 403 before upgrade.
        status_bad, _, w_bad = await handshake("/numbers", "https://evil.example.com")
        assert "403" in status_bad
        w_bad.close()
        await w_bad.wait_closed()

        # 2. Trusted Origin -> HTTP 101 + JSON unit/terminal frames + close 1000.
        status_ok, r_ok, w_ok = await handshake("/numbers", TRUSTED_ORIGIN)
        assert "101" in status_ok
        frames: list[dict[str, Any]] = []
        close_code: int | None = None
        while True:
            opcode, payload = await _read_server_frame(r_ok)
            if opcode == 0x1:
                frames.append(json.loads(payload.decode("utf-8")))
            elif opcode == 0x8:
                close_code = struct.unpack("!H", payload[:2])[0]
                break
        assert frames == [
            {"type": "unit", "data": 10},
            {"type": "unit", "data": 20},
            {"type": "terminal", "outcome": "completed", "units": 2},
        ]
        assert close_code == 1000
        w_ok.close()
        await w_ok.wait_closed()

        # 3. Abrupt TCP drop mid-stream cancels suspended producer cleanly.
        status_drop, r_drop, w_drop = await handshake("/hang", TRUSTED_ORIGIN)
        assert "101" in status_drop
        opcode, payload = await _read_server_frame(r_drop)
        assert opcode == 0x1
        assert json.loads(payload.decode("utf-8")) == {"type": "unit", "data": 1}
        await producer_suspended.wait()
        w_drop.close()
        await w_drop.wait_closed()
        await asyncio.wait_for(producer_cancelled.wait(), timeout=2.0)
    finally:
        server.close()
        await server.wait_closed()
