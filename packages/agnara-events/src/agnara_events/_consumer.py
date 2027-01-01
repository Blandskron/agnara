"""Broker-neutral inbound event consumer and settlement runtime (ADR 0101, EVT-03)."""

from __future__ import annotations

import asyncio
import contextlib
import math
import sys
import uuid
from collections import deque
from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from agnara.di import DIContainer
from agnara.execution import (
    ExecutionContext,
    Failure,
    FailureCode,
    Invocation,
    invoke_result,
)
from agnara.schema import TypeSchema, materialize_json

from ._envelope import _decode_cloudevent, _EnvelopeError
from ._exposure import _CompiledEventBinding

__all__: list[str] = []


class _Delivery(Protocol):
    """One received broker delivery supporting manual settlement."""

    @property
    def body(self) -> bytes: ...

    @property
    def content_type(self) -> str | None: ...

    async def acknowledge(self) -> None: ...

    async def reject(self) -> None: ...

    async def release(self) -> None: ...


class _DeliverySource(Protocol):
    """Single-consumer delivery source with explicit stop control."""

    async def receive(self) -> _Delivery | None: ...

    async def stop_receiving(self) -> None: ...


class _SettlementAction(StrEnum):
    """Manual broker settlement operations mapped from canonical outcomes."""

    ACKNOWLEDGE = "acknowledge"
    REJECT = "reject"
    RELEASE = "release"


_RELEASE_FAILURE_CODES = frozenset(
    {
        FailureCode.RATE_LIMITED,
        FailureCode.UNAVAILABLE,
        FailureCode.TIMEOUT,
        FailureCode.INTERNAL_FAILURE,
    }
)


def _settlement_for_failure(code: FailureCode) -> _SettlementAction:
    """Map every canonical ``FailureCode`` to reject or bounded redelivery."""
    if code in _RELEASE_FAILURE_CODES:
        return _SettlementAction.RELEASE
    return _SettlementAction.REJECT


@dataclass(frozen=True, slots=True)
class _ConsumerBudgets:
    """Finite positive monotonic attempt and shutdown budgets owned by the host."""

    attempt_seconds: float
    shutdown_seconds: float

    def __post_init__(self) -> None:
        for name, value in (
            ("attempt_seconds", self.attempt_seconds),
            ("shutdown_seconds", self.shutdown_seconds),
        ):
            if (
                isinstance(value, bool)
                or not isinstance(value, int | float)
                or not math.isfinite(value)
                or value <= 0
            ):
                raise ValueError(f"{name} must be a finite positive number")
            object.__setattr__(self, name, float(value))


@dataclass(frozen=True, slots=True)
class _ConsumerDiagnostic:
    """Redacted per-delivery record containing no payloads or raw exception text."""

    correlation_id: str
    subscription_id: str
    outcome: str
    settlement: str


class _SettlementUncertaintyError(RuntimeError):
    """Raised when settling a delivery fails and the channel cannot be reused."""

    def __init__(
        self,
        *,
        correlation_id: str,
        subscription_id: str,
        outcome: str,
        intended_action: _SettlementAction,
    ) -> None:
        self.correlation_id = correlation_id
        self.subscription_id = subscription_id
        self.outcome = outcome
        self.intended_action = intended_action
        super().__init__(
            f"settlement uncertainty for subscription={subscription_id} "
            f"correlation_id={correlation_id} outcome={outcome} "
            f"intended={intended_action.value}"
        )


async def _cancel_and_join[T](task: asyncio.Task[T]) -> T | None:
    """Stop owned work and keep any result it hands back during cancellation."""
    if not task.done():
        task.cancel()
        # Wait for the child without swallowing cancellation of the consumer.
        await asyncio.wait((task,))
    if task.cancelled() or task.exception() is not None:
        return None
    return task.result()


async def _finish_shutdown(
    cleanup: Coroutine[object, object, None], interrupted: Exception | asyncio.CancelledError | None
) -> None:
    """Join one settlement before surfacing a stop failure or caller cancellation."""
    task = asyncio.create_task(cleanup)
    while not task.done():
        try:
            # Cancelling the waiter must never interrupt or repeat a broker operation.
            await asyncio.wait((task,))
        except asyncio.CancelledError as cancelled:
            interrupted = cancelled
    try:
        task.result()
    except Exception as error:
        if isinstance(interrupted, asyncio.CancelledError):
            raise interrupted from error
        raise
    if interrupted is not None:
        raise interrupted


async def _settle(
    delivery: _Delivery,
    action: _SettlementAction,
    *,
    correlation_id: str,
    subscription_id: str,
    outcome: str,
) -> None:
    try:
        if action is _SettlementAction.ACKNOWLEDGE:
            await delivery.acknowledge()
        elif action is _SettlementAction.REJECT:
            await delivery.reject()
        else:
            await delivery.release()
    except asyncio.CancelledError:
        raise
    except Exception as error:
        raise _SettlementUncertaintyError(
            correlation_id=correlation_id,
            subscription_id=subscription_id,
            outcome=outcome,
            intended_action=action,
        ) from error


async def _consume_inbound_events(
    binding: _CompiledEventBinding,
    container: DIContainer,
    source: _DeliverySource,
    *,
    budgets: _ConsumerBudgets,
    stop_event: asyncio.Event,
    on_diagnostic: Callable[[_ConsumerDiagnostic], None] | None = None,
    diagnostic_limit: int = 256,
    input_materializer: Callable[[TypeSchema, object], object] | None = materialize_json,
) -> tuple[_ConsumerDiagnostic, ...]:
    """Return the latest diagnostic_limit settlements in delivery order.

    Set the limit to zero to retain none. The synchronous on_diagnostic
    callback still observes each successful settlement as it happens.
    """
    if not isinstance(binding, _CompiledEventBinding):
        raise TypeError("binding must be a _CompiledEventBinding")
    if not isinstance(container, DIContainer):
        raise TypeError("container must be a DIContainer")
    if not isinstance(budgets, _ConsumerBudgets):
        raise TypeError("budgets must be a _ConsumerBudgets")
    if type(diagnostic_limit) is not int or not 0 <= diagnostic_limit <= sys.maxsize:
        raise ValueError("diagnostic_limit must be a non-negative integer up to sys.maxsize")

    subscription_id = binding.exposure.subscription_id
    diagnostics: deque[_ConsumerDiagnostic] = deque(maxlen=diagnostic_limit)

    async def settle_and_record(
        delivery: _Delivery, correlation_id: str, outcome: str, action: _SettlementAction
    ) -> None:
        await _settle(
            delivery,
            action,
            correlation_id=correlation_id,
            subscription_id=subscription_id,
            outcome=outcome,
        )
        if diagnostic_limit == 0 and on_diagnostic is None:
            return
        entry = _ConsumerDiagnostic(
            correlation_id=correlation_id,
            subscription_id=subscription_id,
            outcome=outcome,
            settlement=action.value,
        )
        diagnostics.append(entry)
        if on_diagnostic is not None:
            on_diagnostic(entry)

    async def release_pending(receive_task: asyncio.Task[_Delivery | None]) -> None:
        # A source may finish receive() during stop_receiving() or return a
        # delivery in response to cancellation. Only the joined result is final.
        unstarted = await _cancel_and_join(receive_task)
        if unstarted is not None:
            await settle_and_record(
                unstarted, uuid.uuid4().hex, "stopped_before_entry", _SettlementAction.RELEASE
            )

    async def next_delivery() -> _Delivery | None:
        if stop_event.is_set():
            await source.stop_receiving()
            return None
        receive_task = asyncio.create_task(source.receive())
        stop_task = asyncio.create_task(stop_event.wait())
        interrupted: Exception | asyncio.CancelledError | None = None
        try:
            done, _ = await asyncio.wait(
                (receive_task, stop_task),
                return_when=asyncio.FIRST_COMPLETED,
            )
            await _cancel_and_join(stop_task)
            if stop_task not in done and not stop_event.is_set():
                return receive_task.result()
        except asyncio.CancelledError as cancelled:
            interrupted = cancelled
            await _cancel_and_join(stop_task)

        try:
            await source.stop_receiving()
        except (Exception, asyncio.CancelledError) as error:
            if interrupted is None:
                interrupted = error
        await _finish_shutdown(release_pending(receive_task), interrupted)
        return None

    while True:
        delivery = await next_delivery()
        if delivery is None:
            break

        correlation_id = uuid.uuid4().hex
        try:
            decoded = _decode_cloudevent(
                delivery.body,
                delivery.content_type,
                expected_type=binding.exposure.event_type,
            )
        except _EnvelopeError as error:
            await settle_and_record(
                delivery, correlation_id, error.category, _SettlementAction.REJECT
            )
            continue

        deadline = asyncio.get_running_loop().time() + budgets.attempt_seconds
        context = ExecutionContext(
            Invocation(
                binding.plan.definition.id,
                dict(decoded.data),
                {},
                deadline=deadline,
            ),
            container,
            principal=binding.exposure.principal,
        )

        invoke_task = asyncio.create_task(
            invoke_result(
                binding.plan,
                context,
                input_materializer=input_materializer,
            )
        )
        stop_wait = asyncio.create_task(stop_event.wait())
        stopped_during_attempt = False
        interrupted: Exception | asyncio.CancelledError | None = None
        result = None
        try:
            done, _ = await asyncio.wait(
                (invoke_task, stop_wait),
                return_when=asyncio.FIRST_COMPLETED,
            )
            await _cancel_and_join(stop_wait)
            stopped_during_attempt = stop_wait in done or stop_event.is_set()
            if stopped_during_attempt:
                try:
                    await source.stop_receiving()
                except Exception as error:
                    # The source failed, but we still own this invocation and delivery.
                    interrupted = error
            if invoke_task in done:
                result = await invoke_task
            else:
                try:
                    async with asyncio.timeout(budgets.shutdown_seconds):
                        result = await invoke_task
                except TimeoutError:
                    result = await _cancel_and_join(invoke_task)
        except asyncio.CancelledError as cancelled:
            interrupted = cancelled
            await _cancel_and_join(stop_wait)
            result = await _cancel_and_join(invoke_task)
            if not stopped_during_attempt:
                stopped_during_attempt = True
                with contextlib.suppress(Exception):
                    await source.stop_receiving()

        if result is None:
            outcome = "cancelled"
            action = _SettlementAction.RELEASE
        elif isinstance(result, Failure):
            outcome = result.code.value
            action = _settlement_for_failure(result.code)
        else:
            # ADR 0101: discard successful output after acknowledgement.
            outcome = "success"
            action = _SettlementAction.ACKNOWLEDGE

        settlement = settle_and_record(delivery, correlation_id, outcome, action)
        if stopped_during_attempt:
            await _finish_shutdown(settlement, interrupted)
            break
        await settlement

    return tuple(diagnostics)
