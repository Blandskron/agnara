"""Runtime behavior for the explicit ADR 0091 idempotency boundary."""

from __future__ import annotations

import asyncio
import gc
import json
from collections.abc import Callable
from typing import Any, NoReturn
from weakref import ref

import pytest

from agnara.capability import CapabilityDefinition, CapabilityId, Confirmation, Idempotency
from agnara.core.di import DIContainer, DIRegistry
from agnara.execution import (
    ExecutionContext,
    ExecutionPlan,
    Failure,
    FailureCode,
    IdempotencyClaimed,
    IdempotencyCompleted,
    IdempotencyInvocation,
    IdempotencyReservation,
    IdempotencyResultCodec,
    IdempotencyScope,
    IdempotencyStorageError,
    IdempotencyStore,
    InMemoryIdempotencyStore,
    Invocation,
    Success,
    TelemetryHook,
    invoke_result,
)
from agnara.policy import AnonymousPrincipal, ConfirmationEvidence, ConfirmationVerdict, Principal


class JsonCodec:
    def encode(self, value: object, /) -> bytes:
        return json.dumps(value, sort_keys=True).encode("utf-8")

    def decode(self, payload: bytes, /) -> object:
        return json.loads(payload)


CAPTURE = CapabilityId.parse("payments.capture")


def plan_for(
    handler: Callable[..., Any],
    *,
    idempotency: Idempotency = Idempotency.YES,
    output: Any = Any,
    hooks: tuple[TelemetryHook, ...] = (),
) -> ExecutionPlan:
    registry = DIRegistry()
    definition = CapabilityDefinition.declare(
        id=CAPTURE,
        handler=handler,
        idempotency=idempotency,
        output=output,
    )
    return ExecutionPlan.compile(definition, registry, hooks=hooks)


def context_for(
    plan: ExecutionPlan,
    store: IdempotencyStore,
    *,
    key: str = "capture-1",
    fingerprint: bytes = b"capture-a",
    principal: Principal | None = None,
    scope_capability: CapabilityId = CAPTURE,
    scope_principal: str | None = None,
    codec: IdempotencyResultCodec | None = None,
    evidence: ConfirmationEvidence | None = None,
) -> ExecutionContext:
    resolved_principal = principal or Principal("customer-1")
    scope = IdempotencyScope(
        scope_capability,
        resolved_principal.identity if scope_principal is None else scope_principal,
        key,
        fingerprint,
    )
    return ExecutionContext(
        Invocation(plan.definition.id, {}, {}),
        DIContainer(DIRegistry()),
        principal=resolved_principal,
        confirmation_evidence=evidence,
        idempotency=IdempotencyInvocation(scope, store, codec or JsonCodec(), 30, 60),
    )


@pytest.mark.parametrize("explicit", [False, True])
def test_success_stores_only_the_payload_and_replays_until_result_expiry(explicit: bool) -> None:
    async def run() -> None:
        now = 0.0
        effects = []

        def capture() -> Any:
            effects.append("charge")
            receipt = {"charged": len(effects)}
            return Success(receipt) if explicit else receipt

        plan = plan_for(capture, output=dict[str, int])
        store = InMemoryIdempotencyStore(clock=lambda: now)
        context = context_for(plan, store)
        first = await invoke_result(plan, context)
        assert first == Success({"charged": 1})
        assert context.idempotency is not None
        record = await store.lookup(context.idempotency.scope)
        assert isinstance(record, IdempotencyCompleted)
        assert record.result == b'{"charged": 1}'
        now = 30
        replay = await invoke_result(plan, context_for(plan, store))
        assert replay == first
        assert replay.execution_id == first.execution_id == record.execution_id
        now = 60
        assert await invoke_result(plan, context_for(plan, store)) == Success({"charged": 2})

    asyncio.run(run())


def test_replay_checks_the_current_output_contract_without_repeating_the_effect() -> None:
    async def run() -> None:
        effects = []

        def capture() -> str:
            effects.append("charge")
            return "private receipt"

        store = InMemoryIdempotencyStore()
        old = plan_for(capture, output=str)
        new = plan_for(capture, output=int)
        first = await invoke_result(old, context_for(old, store))
        assert first == Success("private receipt")
        replay = await invoke_result(new, context_for(new, store))
        assert replay == Failure(FailureCode.UNAVAILABLE, "idempotency storage is unavailable")
        assert replay.execution_id == first.execution_id
        assert await invoke_result(old, context_for(old, store)) == first
        assert effects == ["charge"]

    asyncio.run(run())


@pytest.mark.parametrize("decoded", [Failure(FailureCode.FORBIDDEN, "private"), Success(1)])
def test_replay_cannot_inject_a_canonical_outcome(decoded: object) -> None:
    class OutcomeCodec(JsonCodec):
        def decode(self, payload: bytes, /) -> object:
            return decoded

    async def run() -> None:
        store = InMemoryIdempotencyStore()
        plan = plan_for(lambda: 1)
        assert await invoke_result(plan, context_for(plan, store)) == Success(1)
        replay = await invoke_result(plan, context_for(plan, store, codec=OutcomeCodec()))
        assert replay == Failure(FailureCode.UNAVAILABLE, "idempotency storage is unavailable")

    asyncio.run(run())


def test_parallel_readers_can_replay_a_confirmed_receipt() -> None:
    async def run() -> None:
        reading = asyncio.Event()
        resume = asyncio.Event()

        class Store(InMemoryIdempotencyStore):
            async def claim(self, scope: IdempotencyScope, *, lease_ttl: float) -> Any:
                claim = await super().claim(scope, lease_ttl=lease_ttl)
                if isinstance(claim, IdempotencyCompleted) and not reading.is_set():
                    reading.set()
                    await resume.wait()
                return claim

        store = Store(max_entries=1)
        plan = plan_for(lambda: "receipt")
        first = await invoke_result(plan, context_for(plan, store))
        reader = asyncio.create_task(invoke_result(plan, context_for(plan, store)))
        await asyncio.wait_for(reading.wait(), timeout=5)
        other = await invoke_result(plan, context_for(plan, store))
        resume.set()
        assert await reader == other == first == Success("receipt")
        assert other.execution_id == first.execution_id

    asyncio.run(run())


def test_anonymous_identity_is_a_single_shared_namespace() -> None:
    async def run() -> None:
        effects = []

        def capture() -> int:
            effects.append("charge")
            return len(effects)

        plan = plan_for(capture)
        store = InMemoryIdempotencyStore()
        for caller in (
            AnonymousPrincipal(),
            AnonymousPrincipal({"user": "other"}),
            Principal("anonymous"),
        ):
            assert await invoke_result(plan, context_for(plan, store, principal=caller)) == Success(
                1
            )
        assert await invoke_result(plan, context_for(plan, store)) == Success(2)

    asyncio.run(run())


def test_scope_and_confirmation_precede_store_access_even_for_replays() -> None:
    events = []

    class Verifier:
        async def verify(
            self, evidence: ConfirmationEvidence, **kwargs: Any
        ) -> ConfirmationVerdict:
            events.append("verify")
            return ConfirmationVerdict.VALID

    class ObservedStore(InMemoryIdempotencyStore):
        async def claim(self, scope: IdempotencyScope, *, lease_ttl: float) -> Any:
            events.append("claim")
            return await super().claim(scope, lease_ttl=lease_ttl)

    async def run() -> None:
        def capture() -> str:
            events.append("capture")
            return "captured"

        plan = ExecutionPlan.compile(
            CapabilityDefinition.declare(
                id=CAPTURE,
                handler=capture,
                idempotency=Idempotency.YES,
                scopes=("payments:write",),
                confirmation=Confirmation.REQUIRED,
            ),
            DIRegistry(),
            confirmation_verifier=Verifier(),
        )
        store = ObservedStore()
        allowed = Principal("customer-1", scopes={"payments:write"})
        evidence = ConfirmationEvidence("approved")
        for attempt in range(2):
            denied = await invoke_result(plan, context_for(plan, store, evidence=evidence))
            assert isinstance(denied, Failure) and denied.code is FailureCode.FORBIDDEN
            missing = await invoke_result(plan, context_for(plan, store, principal=allowed))
            assert isinstance(missing, Failure) and missing.code is FailureCode.INTERACTION_REQUIRED
            assert events == []
            confirmed = context_for(plan, store, principal=allowed, evidence=evidence)
            assert await invoke_result(plan, confirmed) == Success("captured")
            assert events == (
                ["verify", "claim", "capture"] if attempt == 0 else ["verify", "claim"]
            )
            events.clear()

    asyncio.run(run())


def test_completed_duplicate_reuses_success_without_repeating_handler_effects() -> None:
    async def run() -> None:
        effects = 0

        def capture() -> dict[str, str]:
            nonlocal effects
            effects += 1
            return {"status": "captured"}

        plan = plan_for(capture)
        store = InMemoryIdempotencyStore()
        first_context = context_for(plan, store)
        duplicate_context = context_for(plan, store)

        first = await invoke_result(plan, first_context)
        duplicate = await invoke_result(plan, duplicate_context)

        assert first == Success({"status": "captured"})
        assert duplicate == Success({"status": "captured"})
        assert effects == 1
        assert duplicate_context.execution_id == first_context.execution_id
        assert duplicate.execution_id == first.execution_id == first_context.execution_id

    asyncio.run(run())


def test_simultaneous_duplicate_observes_in_progress_and_never_runs_handler_twice() -> None:
    async def run() -> None:
        started = asyncio.Event()
        release = asyncio.Event()
        effects = 0

        async def capture() -> str:
            nonlocal effects
            effects += 1
            if effects > 1:
                return "captured"
            started.set()
            await release.wait()
            return "captured"

        plan = plan_for(capture)
        store = InMemoryIdempotencyStore()
        first_task = asyncio.create_task(invoke_result(plan, context_for(plan, store)))
        await started.wait()
        duplicate = await invoke_result(plan, context_for(plan, store))
        release.set()
        first = await first_task

        assert duplicate == Failure(
            FailureCode.CONFLICT, "idempotency request is already in progress"
        )
        assert first == Success("captured")
        assert effects == 1

    asyncio.run(run())


def test_many_simultaneous_duplicates_never_run_effects_twice_and_reuse_after_completion() -> None:
    async def run() -> None:
        started = asyncio.Event()
        release = asyncio.Event()
        effects = 0

        async def capture() -> str:
            nonlocal effects
            effects += 1
            started.set()
            await release.wait()
            return "captured"

        plan = plan_for(capture)
        store = InMemoryIdempotencyStore()
        first_task = asyncio.create_task(invoke_result(plan, context_for(plan, store)))
        await started.wait()
        duplicates = await asyncio.gather(
            *(invoke_result(plan, context_for(plan, store)) for _ in range(32))
        )
        assert (
            duplicates
            == [Failure(FailureCode.CONFLICT, "idempotency request is already in progress")] * 32
        )
        assert effects == 1

        release.set()
        assert await first_task == Success("captured")
        assert await invoke_result(plan, context_for(plan, store)) == Success("captured")
        assert effects == 1

    asyncio.run(run())


def test_failure_releases_the_claim_for_a_later_explicit_attempt() -> None:
    async def run() -> None:
        effects = 0

        def capture() -> str:
            nonlocal effects
            effects += 1
            if effects == 1:
                raise RuntimeError("downstream failed")
            return "captured"

        plan = plan_for(capture)
        store = InMemoryIdempotencyStore()

        failed = await invoke_result(plan, context_for(plan, store))
        succeeded = await invoke_result(plan, context_for(plan, store))

        assert failed == Failure(FailureCode.INTERNAL_FAILURE, "capability invocation failed")
        assert succeeded == Success("captured")
        assert effects == 2

    asyncio.run(run())


def test_cancellation_releases_the_claim_without_becoming_a_cached_failure() -> None:
    async def run() -> None:
        started = asyncio.Event()
        effects = 0

        async def capture() -> str:
            nonlocal effects
            effects += 1
            if effects > 1:
                return "captured"
            started.set()
            await asyncio.Event().wait()
            return "unreachable"

        plan = plan_for(capture)
        store = InMemoryIdempotencyStore()
        task = asyncio.create_task(invoke_result(plan, context_for(plan, store)))
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

        replacement = await invoke_result(plan, context_for(plan, store))

        assert replacement == Success("captured")
        assert effects == 2

    asyncio.run(run())


@pytest.mark.parametrize("failure", ["encode", "rejected", "outage", "lost_ack"])
def test_unconfirmed_success_blocks_reexecution_beyond_lease_and_result_ttl(failure: str) -> None:
    class BrokenCodec(JsonCodec):
        def encode(self, value: object, /) -> bytes:
            raise ValueError("private receipt")

    class Store(InMemoryIdempotencyStore):
        async def complete(
            self, reservation: IdempotencyReservation, result: bytes, *, result_ttl: float
        ) -> bool:
            if reservation.scope.key != "capture-1":
                return await super().complete(reservation, result, result_ttl=result_ttl)
            if failure == "rejected":
                return False
            if failure == "lost_ack":
                assert await super().complete(reservation, result, result_ttl=result_ttl)
            raise IdempotencyStorageError("storage secret")

    async def run() -> None:
        effects = []
        now = 0.0
        store = Store(clock=lambda: now)

        def capture() -> int:
            effects.append("charge")
            return len(effects)

        plan = plan_for(capture)
        codec = BrokenCodec() if failure == "encode" else JsonCodec()
        failed = await invoke_result(plan, context_for(plan, store, codec=codec))
        assert failed == Failure(FailureCode.UNAVAILABLE, "idempotency storage is unavailable")
        now = 61
        fresh = plan_for(capture)
        for fingerprint in (b"capture-a", b"changed"):
            retry = await invoke_result(fresh, context_for(fresh, store, fingerprint=fingerprint))
            assert isinstance(retry, Failure) and retry.code is FailureCode.CONFLICT
        assert effects == ["charge"]
        decided = context_for(fresh, store, key="reconciled-attempt")
        assert await invoke_result(fresh, decided) == Success(2)

    asyncio.run(run())


def test_lease_expiry_during_publication_and_cancellation_do_not_unlock_effect() -> None:
    async def run() -> None:
        publishing = asyncio.Event()
        now = 0.0
        effects = []

        class Store(InMemoryIdempotencyStore):
            async def complete(
                self, reservation: IdempotencyReservation, result: bytes, *, result_ttl: float
            ) -> bool:
                if not publishing.is_set():
                    publishing.set()
                    await asyncio.Event().wait()
                return False

        def capture() -> str:
            effects.append("charge")
            return "captured"

        plan = plan_for(capture)
        store = Store(clock=lambda: now)
        owner = asyncio.create_task(invoke_result(plan, context_for(plan, store)))
        await asyncio.wait_for(publishing.wait(), timeout=5)
        now = 30
        concurrent = await invoke_result(plan, context_for(plan, store))
        owner.cancel()
        with pytest.raises(asyncio.CancelledError):
            await owner
        now = 90
        retry = await invoke_result(plan, context_for(plan, store))
        for result in (concurrent, retry):
            assert isinstance(result, Failure) and result.code is FailureCode.CONFLICT
        assert effects == ["charge"]

    asyncio.run(run())


def test_invalid_handler_output_and_capacity_pressure_cannot_displace_an_uncertain_effect() -> None:
    async def run() -> None:
        now = 0.0
        store = InMemoryIdempotencyStore(max_entries=1, clock=lambda: now)
        effects = []

        def capture() -> str:
            effects.append("charge")
            return "invalid receipt"

        plan = plan_for(capture, output=int)
        invalid = await invoke_result(plan, context_for(plan, store))
        assert isinstance(invalid, Failure) and invalid.code is FailureCode.INTERNAL_FAILURE
        now = 30
        other = await invoke_result(plan, context_for(plan, store, key="other"))
        assert isinstance(other, Failure) and other.code is FailureCode.UNAVAILABLE
        duplicate = await invoke_result(plan, context_for(plan, store))
        assert isinstance(duplicate, Failure) and duplicate.code is FailureCode.CONFLICT
        assert effects == ["charge"]

    asyncio.run(run())


def test_unresolved_attempts_use_store_identity_and_release_retired_stores() -> None:
    class ExternalStore:
        def __init__(self) -> None:
            self.backend = InMemoryIdempotencyStore(clock=lambda: now)

        async def claim(self, scope: IdempotencyScope, *, lease_ttl: float) -> Any:
            return await self.backend.claim(scope, lease_ttl=lease_ttl)

        async def lookup(self, scope: IdempotencyScope) -> Any:
            return await self.backend.lookup(scope)

        async def abandon(self, reservation: IdempotencyReservation) -> bool:
            return await self.backend.abandon(reservation)

        def __eq__(self, other: object) -> bool:
            return isinstance(other, ExternalStore)

        async def complete(
            self, reservation: IdempotencyReservation, result: bytes, *, result_ttl: float
        ) -> bool:
            return False

    now = 0.0
    effects = []

    def capture() -> int:
        effects.append("charge")
        return len(effects)

    plan = plan_for(capture)
    store = ExternalStore()
    retired = ref(store)
    failed = asyncio.run(invoke_result(plan, context_for(plan, store)))
    assert isinstance(failed, Failure) and failed.code is FailureCode.UNAVAILABLE
    now = 30
    duplicate = asyncio.run(invoke_result(plan, context_for(plan, store)))
    assert isinstance(duplicate, Failure) and duplicate.code is FailureCode.CONFLICT
    assert effects == ["charge"]
    asyncio.run(invoke_result(plan, context_for(plan, ExternalStore())))
    assert effects == ["charge", "charge"]
    del store
    gc.collect()
    assert retired() is None


def test_completed_result_storage_failure_fails_closed_and_keeps_the_lease() -> None:
    class CompleteFailsStore(InMemoryIdempotencyStore):
        async def complete(
            self,
            reservation: IdempotencyReservation,
            result: bytes,
            *,
            result_ttl: float,
        ) -> bool:
            raise IdempotencyStorageError("unavailable")

    async def run() -> None:
        effects = 0

        def capture() -> str:
            nonlocal effects
            effects += 1
            return "captured"

        plan = plan_for(capture)
        store = CompleteFailsStore()

        failed = await invoke_result(plan, context_for(plan, store))
        duplicate = await invoke_result(plan, context_for(plan, store))

        assert failed == Failure(FailureCode.UNAVAILABLE, "idempotency storage is unavailable")
        assert duplicate == Failure(
            FailureCode.CONFLICT, "idempotency request is already in progress"
        )
        assert effects == 1

    asyncio.run(run())


def test_completion_returning_false_fails_closed_and_keeps_the_lease() -> None:
    class CompleteFalseStore(InMemoryIdempotencyStore):
        async def complete(
            self,
            reservation: IdempotencyReservation,
            result: bytes,
            *,
            result_ttl: float,
        ) -> bool:
            return False

    async def run() -> None:
        effects = 0

        def capture() -> str:
            nonlocal effects
            effects += 1
            return "captured"

        plan = plan_for(capture)
        store = CompleteFalseStore()

        failed = await invoke_result(plan, context_for(plan, store))
        duplicate = await invoke_result(plan, context_for(plan, store))

        assert failed == Failure(FailureCode.UNAVAILABLE, "idempotency storage is unavailable")
        assert duplicate == Failure(
            FailureCode.CONFLICT, "idempotency request is already in progress"
        )
        assert effects == 1

    asyncio.run(run())


def test_abandon_failure_after_handler_failure_fails_closed_without_releasing_claim() -> None:
    class AbandonFailsStore(InMemoryIdempotencyStore):
        async def abandon(self, reservation: IdempotencyReservation) -> bool:
            raise IdempotencyStorageError("storage secret")

    async def run() -> None:
        def capture() -> str:
            raise RuntimeError("handler secret")

        plan = plan_for(capture)
        store = AbandonFailsStore()
        failed = await invoke_result(plan, context_for(plan, store))
        duplicate = await invoke_result(plan, context_for(plan, store))

        assert failed == Failure(FailureCode.UNAVAILABLE, "idempotency storage is unavailable")
        assert duplicate == Failure(
            FailureCode.CONFLICT, "idempotency request is already in progress"
        )
        assert "secret" not in repr(failed)

    asyncio.run(run())


def test_cancellation_remains_cancellation_when_abandon_fails_closed() -> None:
    class AbandonFailsStore(InMemoryIdempotencyStore):
        async def abandon(self, reservation: IdempotencyReservation) -> bool:
            raise IdempotencyStorageError("unavailable")

    async def run() -> None:
        started = asyncio.Event()

        async def capture() -> str:
            started.set()
            await asyncio.Event().wait()
            return "unreachable"

        plan = plan_for(capture)
        store = AbandonFailsStore()
        task = asyncio.create_task(invoke_result(plan, context_for(plan, store)))
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

        duplicate = await invoke_result(plan, context_for(plan, store))
        assert duplicate == Failure(
            FailureCode.CONFLICT, "idempotency request is already in progress"
        )

    asyncio.run(run())


def test_decode_failure_is_unavailable_and_does_not_expose_stored_payload() -> None:
    class DecodeFails:
        def encode(self, value: object, /) -> bytes:
            return b"opaque-secret-payload"

        def decode(self, payload: bytes, /) -> object:
            raise ValueError("decode secret")

    async def run() -> None:
        plan = plan_for(lambda: "captured")
        store = InMemoryIdempotencyStore()
        first = await store.claim(
            IdempotencyScope(CAPTURE, "customer-1", "capture-1", b"capture-a"),
            lease_ttl=30,
        )
        assert isinstance(first, IdempotencyClaimed)
        assert await store.complete(first.reservation, b"opaque-secret-payload", result_ttl=60)

        result = await invoke_result(plan, context_for(plan, store, codec=DecodeFails()))

        assert result == Failure(FailureCode.UNAVAILABLE, "idempotency storage is unavailable")
        assert "opaque-secret-payload" not in repr(result)
        assert "decode secret" not in repr(result)

    asyncio.run(run())


def test_scope_must_match_the_current_capability_and_principal_before_claiming() -> None:
    async def run() -> None:
        effects = 0

        def capture() -> str:
            nonlocal effects
            effects += 1
            return "captured"

        plan = plan_for(capture)
        store = InMemoryIdempotencyStore()
        wrong_capability = context_for(
            plan,
            store,
            scope_capability=CapabilityId.parse("orders.capture"),
        )
        wrong_principal = context_for(plan, store, scope_principal="customer-2")

        assert isinstance(await invoke_result(plan, wrong_capability), Failure)
        assert isinstance(await invoke_result(plan, wrong_principal), Failure)
        assert effects == 0
        assert (
            await store.lookup(IdempotencyScope(CAPTURE, "customer-1", "capture-1", b"capture-a"))
            is None
        )

    asyncio.run(run())


def test_store_failure_fails_closed_before_handler_work() -> None:
    class BrokenStore(InMemoryIdempotencyStore):
        async def claim(self, scope: IdempotencyScope, *, lease_ttl: float) -> NoReturn:
            raise IdempotencyStorageError("unavailable")

    async def run() -> None:
        effects = 0

        def capture() -> str:
            nonlocal effects
            effects += 1
            return "captured"

        plan = plan_for(capture)
        result = await invoke_result(plan, context_for(plan, BrokenStore()))

        assert result == Failure(FailureCode.UNAVAILABLE, "idempotency storage is unavailable")
        assert effects == 0

    asyncio.run(run())


@pytest.mark.parametrize("declared", [Idempotency.NO, Idempotency.UNKNOWN])
def test_non_idempotent_declarations_reject_an_explicit_reuse_option(declared: Idempotency) -> None:
    async def run() -> None:
        effects = 0

        def capture() -> str:
            nonlocal effects
            effects += 1
            return "captured"

        plan = plan_for(capture, idempotency=declared)
        result = await invoke_result(plan, context_for(plan, InMemoryIdempotencyStore()))

        assert result == Failure(FailureCode.INTERNAL_FAILURE, "capability invocation failed")
        assert effects == 0

    asyncio.run(run())
