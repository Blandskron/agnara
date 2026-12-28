"""ASGI 3.0 WebSocket streaming projection of an owned capability stream (ADR 0104).

This module implements the bounded, unidirectional WebSocket projection decided
by ADR 0104:

* **Fail-closed ``Origin`` verification before ``websocket.accept``** (D2):
  every exposure requires an explicit, non-empty allowlist of normalized
  ``scheme://host[:port]`` origins without wildcards. Missing or untrusted
  origins close pre-accept with RFC 6455 code ``1008`` before any DI provider
  opens.
* **Handshake-bound Option A inputs with pre-accept first pull** (D3):
  only ``PATH``, ``QUERY``, ``HEADER`` and ``COOKIE`` bindings are permitted;
  binding, schema materialization, policy evaluation, DI acquisition and the
  first unit pull complete before ``websocket.accept``.
* **Strict finite UTF-8 JSON text frames and redaction** (D4):
  outbound frames carry ``unit``, ``terminal`` or ``interrupted`` envelopes
  bounded by ``max_frame_bytes`` (default 64 KiB) with uniform redaction for
  ``internal_failure`` and explicit RFC 6455 close codes (``1000``, ``1008``,
  ``1011``).
* **Pull-coupled backpressure, structured disconnect watch and monotonic
  deadlines** (D5, D6):
  one pull per completed ``send(...)``, an owned ``websocket.receive`` watcher
  cancelling suspended producers on disconnect or unexpected client frames
  (leaving zero surviving tasks), and one monotonic deadline bounding both
  pulls and outbound sends.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
from collections.abc import Awaitable, Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

from agnara.capability import CapabilityId
from agnara.core.di.resolver import DIContainer
from agnara.execution import (
    CapabilityStream,
    ExecutionContext,
    ExecutionPlan,
    Failure,
    FailureCode,
    Invocation,
    StreamInterrupted,
    StreamTerminal,
    classify_failure,
    open_stream,
)
from agnara.schema import materialize_json
from agnara_http._binding import (
    _BODY_SOURCES,
    _bind_request,
    _HTTPBindingPlan,
    _InputBinding,
    _RequestBindingError,
)
from agnara_http._dispatch import _DispatchOptions, _routed_path
from agnara_http._identity import _RequestIdentityError, _tracking_id
from agnara_http._response import _ResponseSerializationError, _to_json_value
from agnara_http._routing import (
    _FrozenRouteRegistry,
    _parse_template,
    _RouteRegistry,
)

type _Scope = dict[str, Any]
type _Message = dict[str, Any]
type _Receive = Callable[[], Awaitable[_Message]]
type _Send = Callable[[_Message], Awaitable[None]]

_LOGGER = logging.getLogger("agnara_http")

#: Default ceiling for one UTF-8 encoded WebSocket text frame (ADR 0104 D4).
_DEFAULT_MAX_FRAME_BYTES = 65_536

#: Internal method key inside the dedicated WebSocket route registry.
_WS_METHOD = "GET"

#: Redacted error payload for unexpected internal failures (ADR 0104 D4).
_REDACTED_ERROR: dict[str, str] = {
    "code": FailureCode.INTERNAL_FAILURE.value,
    "message": "capability invocation failed",
}

#: Canonical failure codes that map to RFC 6455 close code 1011 (Internal Error).
_INTERNAL_CLOSE_CODES = frozenset(
    {
        FailureCode.INTERNAL_FAILURE,
        FailureCode.UNAVAILABLE,
        FailureCode.TIMEOUT,
    }
)


class _WebSocketDefinitionError(ValueError):
    """A WebSocket exposure is not one this projection can serve truthfully."""


def _normalize_origin(origin: str) -> str:
    """Normalize and validate one exact ``scheme://host[:port]`` origin."""
    if not isinstance(origin, str):
        raise _WebSocketDefinitionError(
            f"allowed_origins entries must be strings, got {type(origin).__name__}"
        )
    if not origin or origin != origin.strip():
        raise _WebSocketDefinitionError(
            f"allowed_origins entry {origin!r} must be a non-empty origin without whitespace"
        )
    if "*" in origin:
        raise _WebSocketDefinitionError(
            f"allowed_origins entry {origin!r} must not contain wildcards (ADR 0104 D2)"
        )
    try:
        origin.encode("ascii")
    except UnicodeEncodeError as error:
        raise _WebSocketDefinitionError(
            f"allowed_origins entry {origin!r} must contain ASCII characters only"
        ) from error

    parsed = urlsplit(origin)
    scheme = parsed.scheme.lower()
    if scheme not in {"http", "https"}:
        raise _WebSocketDefinitionError(
            f"allowed_origins entry {origin!r} must use 'http' or 'https' scheme"
        )
    if parsed.path or parsed.query or parsed.fragment or parsed.username or parsed.password:
        raise _WebSocketDefinitionError(
            f"allowed_origins entry {origin!r} must contain only scheme, host and optional port"
        )
    hostname = parsed.hostname
    if not hostname:
        raise _WebSocketDefinitionError(
            f"allowed_origins entry {origin!r} must include a non-empty host"
        )
    try:
        port = parsed.port
    except ValueError as error:
        raise _WebSocketDefinitionError(
            f"allowed_origins entry {origin!r} has an invalid port"
        ) from error

    host_part = f"[{hostname.lower()}]" if ":" in hostname else hostname.lower()
    if port is not None:
        return f"{scheme}://{host_part}:{port}"
    return f"{scheme}://{host_part}"


def _compile_allowed_origins(origins: Sequence[str]) -> frozenset[str]:
    """Validate and freeze an explicit non-empty origin allowlist (ADR 0104 D2)."""
    if isinstance(origins, str | bytes) or not isinstance(origins, Sequence):
        raise _WebSocketDefinitionError(
            "allowed_origins must be a non-empty sequence of origin strings"
        )
    normalized = frozenset(_normalize_origin(origin) for origin in origins)
    if not normalized:
        raise _WebSocketDefinitionError(
            "allowed_origins must be non-empty; fail-closed Origin verification is mandatory "
            "(ADR 0104 D2)"
        )
    return normalized


@dataclass(frozen=True, slots=True)
class _WebSocketProjection:
    """The WebSocket representation contract of one compiled exposure."""

    allowed_origins: frozenset[str]
    max_frame_bytes: int = _DEFAULT_MAX_FRAME_BYTES

    def __post_init__(self) -> None:
        if not isinstance(self.allowed_origins, frozenset) or not self.allowed_origins:
            raise _WebSocketDefinitionError("allowed_origins must be a non-empty frozenset")
        if isinstance(self.max_frame_bytes, bool) or not isinstance(self.max_frame_bytes, int):
            raise _WebSocketDefinitionError("max_frame_bytes must be an integer")
        if self.max_frame_bytes <= 0:
            raise _WebSocketDefinitionError("max_frame_bytes must be a positive number of bytes")


@dataclass(frozen=True, slots=True)
class _WebSocketExposure:
    """One declared WebSocket exposure of a compiled streaming capability."""

    path_template: str
    plan: ExecutionPlan
    bindings: tuple[_InputBinding, ...]
    projection: _WebSocketProjection


@dataclass(frozen=True, slots=True)
class _CompiledWebSocketExposure:
    """What a matched WebSocket route resolves to in one lookup."""

    plan: ExecutionPlan
    binding: _HTTPBindingPlan
    projection: _WebSocketProjection


def _compile_websocket_exposures(
    exposures: Iterable[_WebSocketExposure],
) -> _FrozenRouteRegistry[_CompiledWebSocketExposure]:
    """Validate and freeze all WebSocket exposures before startup completes."""
    registry: _RouteRegistry[_CompiledWebSocketExposure] = _RouteRegistry()
    for exposure in exposures:
        if not isinstance(exposure, _WebSocketExposure):
            raise _WebSocketDefinitionError(
                f"exposures must contain _WebSocketExposure values, got {type(exposure).__name__}"
            )
        target = f"WEBSOCKET {exposure.path_template}"
        if not exposure.plan.streaming:
            raise _WebSocketDefinitionError(
                f"{target}: capability {exposure.plan.definition.id} is not declared streaming, "
                "so it has no units to project over WebSocket (ADR 0104 D1)"
            )
        body_bound = sorted(
            binding.input_name for binding in exposure.bindings if binding.source in _BODY_SOURCES
        )
        if body_bound:
            raise _WebSocketDefinitionError(
                f"{target}: a WebSocket handshake exposure reads no HTTP request body, so "
                f"{', '.join(body_bound)} cannot be bound to a body, form or upload source "
                "(ADR 0104 D3)"
            )
        _, parameter_names = _parse_template(exposure.path_template)
        binding = _HTTPBindingPlan.compile(
            exposure.plan,
            parameter_names,
            exposure.bindings,
        )
        registry.register(
            _WS_METHOD,
            exposure.path_template,
            _CompiledWebSocketExposure(exposure.plan, binding, exposure.projection),
        )
    return registry.freeze()


class _WebSocketDispatcher:
    """Serve ASGI 3.0 ``websocket`` scopes from an immutable route registry."""

    __slots__ = ("_container", "_options", "_routes")

    def __init__(
        self,
        routes: _FrozenRouteRegistry[_CompiledWebSocketExposure],
        di_container: DIContainer,
        options: _DispatchOptions | None = None,
    ) -> None:
        if not isinstance(routes, _FrozenRouteRegistry):
            raise TypeError(f"routes must be a frozen registry, got {type(routes).__name__}")
        if not isinstance(di_container, DIContainer):
            raise TypeError(
                f"di_container must be a DIContainer, got {type(di_container).__name__}"
            )
        self._routes = routes
        self._container = di_container
        self._options = options if options is not None else _DispatchOptions()

    async def __call__(self, scope: _Scope, receive: _Receive, send: _Send) -> None:
        connect = await receive()
        if not isinstance(connect, Mapping):
            await _close_safely(send, 1008)
            return
        connect_type = connect.get("type")
        if connect_type == "websocket.disconnect":
            return
        if connect_type != "websocket.connect":
            await _close_safely(send, 1008)
            return

        path = _routed_path(scope)
        match = self._routes.match(_WS_METHOD, path)
        if match is None:
            await _close_safely(send, 1008)
            return

        exposure = match.route.target
        headers = scope.get("headers", ())
        if not _origin_is_allowed(headers, exposure.projection.allowed_origins):
            await _close_safely(send, 1008)
            return

        try:
            tracking_id = _tracking_id(headers)
        except _RequestIdentityError:
            await _close_safely(send, 1008)
            return

        try:
            payload = await _bind_request(
                exposure.binding,
                path_parameters=match.path_parameters,
                query_string=scope.get("query_string", b""),
                headers=headers,
                receive=receive,
            )
        except _RequestBindingError:
            await _close_safely(send, 1008)
            return

        deadline = self._deadline()
        context = ExecutionContext(
            Invocation(
                capability_id=exposure.plan.definition.id,
                payload=payload,
                metadata={"transport": "websocket", "path": path},
                deadline=deadline,
            ),
            self._container,
            tracking_id=tracking_id,
        )

        await _serve_websocket(
            exposure.plan,
            context,
            exposure.projection,
            target=f"WEBSOCKET {path}",
            deadline=deadline,
            receive=receive,
            send=send,
        )

    def _deadline(self) -> float | None:
        timeout = self._options.timeout
        if timeout is None:
            return None
        return asyncio.get_running_loop().time() + timeout


async def _serve_websocket(
    plan: ExecutionPlan,
    context: ExecutionContext,
    projection: _WebSocketProjection,
    *,
    target: str,
    deadline: float | None,
    receive: _Receive,
    send: _Send,
) -> None:
    """Own and stream one capability invocation over one ASGI WebSocket."""
    consumer = asyncio.current_task()
    if consumer is None:  # pragma: no cover - ASGI always runs inside a task
        raise RuntimeError("the WebSocket projection must run inside an asyncio task")

    stream = open_stream(plan, context, input_materializer=materialize_json)
    async with contextlib.AsyncExitStack() as scope:
        try:
            await scope.enter_async_context(stream)
        except asyncio.CancelledError:
            raise
        except Exception as error:
            failure = classify_failure(error, plan.definition.id)
            await _close_safely(send, _close_code_for_failure(failure.code))
            return

        first_frame: str | None
        try:
            first_unit = await anext(stream)
        except StopAsyncIteration:
            first_frame = None
        except StreamInterrupted as interrupted:
            await _close_safely(send, _close_code_for_failure(interrupted.failure.code))
            return
        else:
            try:
                first_frame = _encode_unit_frame(first_unit, projection.max_frame_bytes)
            except (_ResponseSerializationError, RecursionError) as error:
                _log_unrepresentable(target, plan.definition.id, error)
                await _close_safely(send, 1011)
                return

        try:
            await _send_with_deadline(send, {"type": "websocket.accept"}, deadline)
        except TimeoutError:
            await _close_safely(send, 1011)
            return
        except OSError:
            return

        wire = _WebSocketWire(send, projection, target, plan.definition.id, deadline)
        watch = _WebSocketReceiveWatch(receive, consumer)
        try:
            async with watch:
                if first_frame is not None:
                    sent = await wire.send_unit(first_frame)
                    if sent is _SendOutcome.DISCONNECTED:
                        return
                    if sent is _SendOutcome.TIMED_OUT:
                        await wire.send_interrupted(
                            StreamTerminal.TIMED_OUT,
                            Failure(FailureCode.TIMEOUT, "invocation deadline exceeded"),
                        )
                        return
                await _pump_websocket(stream, wire)
        except asyncio.CancelledError:
            if (watch.disconnected or watch.unexpected_frame) and consumer.uncancel() == 0:
                if watch.unexpected_frame:
                    await _close_safely(send, 1008)
                return
            raise


class _SendOutcome:
    """Tri-state result of sending one outbound WebSocket text frame."""

    SENT = "sent"
    DISCONNECTED = "disconnected"
    TIMED_OUT = "timed_out"


class _WebSocketWire:
    """Owns outbound WebSocket framing and counts units delivered to the peer."""

    __slots__ = ("_capability_id", "_deadline", "_send", "_target", "projection", "units")

    def __init__(
        self,
        send: _Send,
        projection: _WebSocketProjection,
        target: str,
        capability_id: CapabilityId,
        deadline: float | None,
    ) -> None:
        self._send = send
        self.projection = projection
        self._target = target
        self._capability_id = capability_id
        self._deadline = deadline
        self.units = 0

    async def send_unit(self, frame: str) -> str:
        try:
            await _send_with_deadline(
                self._send,
                {"type": "websocket.send", "text": frame},
                self._deadline,
            )
        except TimeoutError:
            return _SendOutcome.TIMED_OUT
        except OSError:
            return _SendOutcome.DISCONNECTED
        self.units += 1
        return _SendOutcome.SENT

    async def send_completed(self) -> None:
        frame = _encode_control_frame(
            {"type": "terminal", "outcome": StreamTerminal.COMPLETED.value, "units": self.units}
        )
        with contextlib.suppress(OSError, TimeoutError):
            await _send_with_deadline(
                self._send,
                {"type": "websocket.send", "text": frame},
                self._deadline,
            )
        await _close_safely(self._send, 1000)

    async def send_interrupted(self, terminal: StreamTerminal, failure: Failure) -> None:
        frame = _encode_control_frame(
            {
                "type": "interrupted",
                "outcome": terminal.value,
                "units": self.units,
                "error": _redact_failure(failure),
            }
        )
        with contextlib.suppress(OSError):
            await self._send({"type": "websocket.send", "text": frame})
        await _close_safely(self._send, _close_code_for_failure(failure.code))

    def log_unrepresentable(self, error: Exception) -> None:
        _log_unrepresentable(self._target, self._capability_id, error)


async def _pump_websocket(stream: CapabilityStream, wire: _WebSocketWire) -> None:
    """Pull, encode and send one unit at a time until exhaustion or failure."""
    while True:
        try:
            unit = await anext(stream)
        except StopAsyncIteration:
            await wire.send_completed()
            return
        except StreamInterrupted as interrupted:
            terminal = stream.terminal or StreamTerminal.INTERRUPTED
            await wire.send_interrupted(terminal, interrupted.failure)
            return

        try:
            frame = _encode_unit_frame(unit, wire.projection.max_frame_bytes)
        except (_ResponseSerializationError, RecursionError) as error:
            wire.log_unrepresentable(error)
            await wire.send_interrupted(
                StreamTerminal.INTERRUPTED,
                Failure(FailureCode.INTERNAL_FAILURE, "capability invocation failed"),
            )
            return

        outcome = await wire.send_unit(frame)
        if outcome is _SendOutcome.DISCONNECTED:
            return
        if outcome is _SendOutcome.TIMED_OUT:
            await wire.send_interrupted(
                StreamTerminal.TIMED_OUT,
                Failure(FailureCode.TIMEOUT, "invocation deadline exceeded"),
            )
            return


class _WebSocketReceiveWatch:
    """Monitor ``websocket.receive`` for peer disconnect or unexpected frames."""

    __slots__ = ("_consumer", "_receive", "_task", "disconnected", "unexpected_frame")

    def __init__(self, receive: _Receive, consumer: asyncio.Task[Any]) -> None:
        self._receive = receive
        self._consumer = consumer
        self._task: asyncio.Task[None] | None = None
        self.disconnected = False
        self.unexpected_frame = False

    async def __aenter__(self) -> _WebSocketReceiveWatch:
        self._task = asyncio.create_task(self._watch())
        return self

    async def _watch(self) -> None:
        while True:
            message = await self._receive()
            if not isinstance(message, Mapping):
                self.unexpected_frame = True
                self._consumer.cancel()
                return
            msg_type = message.get("type")
            if msg_type == "websocket.disconnect":
                self.disconnected = True
                self._consumer.cancel()
                return
            if msg_type == "websocket.receive":
                self.unexpected_frame = True
                self._consumer.cancel()
                return

    async def __aexit__(self, *_: object) -> bool:
        task = self._task
        self._task = None
        if task is None:  # pragma: no cover - always entered before exit
            return False
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            if self._consumer.cancelling():
                raise
        return False


def _origin_is_allowed(
    headers: Iterable[tuple[bytes, bytes]],
    allowed_origins: frozenset[str],
) -> bool:
    """Check that exactly one valid ``Origin`` header matches the allowlist."""
    found: list[str] = []
    for raw_name, raw_value in headers:
        if not isinstance(raw_name, bytes | bytearray) or not isinstance(
            raw_value, bytes | bytearray
        ):
            continue
        if bytes(raw_name).lower() == b"origin":
            try:
                found.append(bytes(raw_value).decode("ascii"))
            except UnicodeDecodeError:
                return False
    if len(found) != 1:
        return False
    try:
        normalized = _normalize_origin(found[0])
    except _WebSocketDefinitionError:
        return False
    return normalized in allowed_origins


def _redact_failure(failure: Failure) -> dict[str, str]:
    if failure.code is FailureCode.INTERNAL_FAILURE:
        return dict(_REDACTED_ERROR)
    return {"code": failure.code.value, "message": failure.message}


def _close_code_for_failure(code: FailureCode) -> int:
    if code in _INTERNAL_CLOSE_CODES:
        return 1011
    return 1008


def _encode_unit_frame(unit: object, max_frame_bytes: int) -> str:
    payload = {"type": "unit", "data": _to_json_value(unit, path="$")}
    encoded = _encode_json_text(payload)
    byte_length = len(encoded.encode("utf-8"))
    if byte_length > max_frame_bytes:
        raise _ResponseSerializationError(
            f"the encoded WebSocket frame is {byte_length} bytes, over the "
            f"{max_frame_bytes} byte limit"
        )
    return encoded


def _encode_control_frame(payload: Mapping[str, Any]) -> str:
    return _encode_json_text(payload)


def _encode_json_text(payload: Mapping[str, Any]) -> str:
    try:
        text = json.dumps(
            payload,
            allow_nan=False,
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
        )
        # Reject unpaired Unicode surrogates before sending UTF-8 text frames.
        text.encode("utf-8")
    except (TypeError, ValueError, UnicodeEncodeError) as error:
        raise _ResponseSerializationError(
            "WebSocket frame is not valid finite UTF-8 JSON"
        ) from error
    return text


async def _send_with_deadline(send: _Send, message: _Message, deadline: float | None) -> None:
    if deadline is None:
        await send(message)
        return
    async with asyncio.timeout_at(deadline):
        await send(message)


async def _close_safely(send: _Send, code: int) -> None:
    with contextlib.suppress(OSError):
        await send({"type": "websocket.close", "code": code})


def _log_unrepresentable(target: str, capability_id: CapabilityId, error: Exception) -> None:
    """Report an operational diagnostic that never carries the value itself."""
    _LOGGER.error(
        "%s: the capability %s produced a unit this WebSocket stream cannot carry: %s",
        target,
        capability_id,
        error,
    )
