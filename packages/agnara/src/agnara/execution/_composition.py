"""Invocation-scoped capability composition primitives."""

from __future__ import annotations

import math
from collections.abc import Mapping
from threading import Lock
from typing import TYPE_CHECKING, Any

from agnara.capability.identity import CapabilityId
from agnara.execution.result import CanonicalResult, Failure, FailureCode

if TYPE_CHECKING:
    from agnara.execution.context import ExecutionContext
    from agnara.execution.runtime import CapabilityRuntime

__all__ = ["CapabilityInvoker"]


class CapabilityInvoker:
    """Invoke one complete-result capability through the current runtime.

    A compiled plan supplies this only for the invocation that owns it. It is
    neither an application nor a registry: a handler can name a target but
    cannot register one, select another runtime, or reuse an execution scope.
    """

    __slots__ = ("_active", "_lock", "_owner")

    def __init__(self, runtime: CapabilityRuntime, context: ExecutionContext) -> None:
        self._owner: tuple[CapabilityRuntime, ExecutionContext] | None = (runtime, context)
        self._lock = Lock()
        self._active = False

    def __copy__(self) -> CapabilityInvoker:
        # Aliases must share the same lifetime, including copies made while active.
        return self

    def _activate(self) -> None:
        with self._lock:
            self._active = True

    def _expire(self) -> None:
        with self._lock:
            self._active = False
            self._owner = None

    async def invoke(
        self,
        capability_id: CapabilityId,
        payload: Mapping[str, Any],
        *,
        timeout: float | None = None,
    ) -> CanonicalResult[Any]:
        """Invoke a target in the same compiled runtime.

        ``timeout`` is a non-negative relative limit. The child receives the
        earlier of that limit and its parent's absolute deadline; it never
        receives parent confirmation or idempotency state.
        A call started after the owning handler exits returns a conflict.
        """
        # Serialize admission with expiry, never holding the lock over child
        # work. Check when awaited, before inspecting the payload or target.
        with self._lock:
            owner = self._owner if self._active else None
        if owner is None:
            return Failure(FailureCode.CONFLICT, "parent invocation has ended")
        runtime, context = owner
        if not isinstance(capability_id, CapabilityId):
            raise TypeError("capability_id must be a CapabilityId")
        if not isinstance(payload, Mapping):
            raise TypeError("payload must be a mapping")
        if timeout is not None and (
            isinstance(timeout, bool)
            or not isinstance(timeout, int | float)
            or not math.isfinite(timeout)
            or timeout < 0
        ):
            raise ValueError("timeout must be a finite non-negative number or None")
        return await runtime._invoke_child(
            context,
            capability_id,
            dict(payload),
            timeout=None if timeout is None else float(timeout),
        )
