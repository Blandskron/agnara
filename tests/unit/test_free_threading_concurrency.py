"""Multi-threaded barrier concurrency, cancellation and cleanup checks (P315-02 / P315-03).

Exercises immutable compiled capability/plan snapshots and the thread-safe
in-memory idempotency store across OS threads while respecting Agnara's
per-event-loop ownership rule for ``DIContainer`` and ``CapabilityRuntime``.
When ``AGNARA_REQUIRE_GIL_DISABLED=1`` is set (the CPython 3.15t validation
lanes), every worker thread also asserts ``Py_GIL_DISABLED`` and
``sys._is_gil_enabled() is False``.
"""

from __future__ import annotations

import asyncio
import hashlib
import os
import sys
import sysconfig
from collections.abc import AsyncIterator
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Lock
from typing import Any

from agnara import Agnara, CapabilityDefinition, CapabilityId, Principal
from agnara.capability import CapabilityRegistry
from agnara.di import DIContainer, DIRegistry, Scope, provider
from agnara.errors import DuplicateCapabilityError, RegistryFrozenError
from agnara.execution import (
    CapabilityInvoker,
    CapabilityRuntime,
    ExecutionContext,
    ExecutionPlan,
    Failure,
    FailureCode,
    IdempotencyInvocation,
    IdempotencyScope,
    InMemoryIdempotencyStore,
    Invocation,
    Success,
)

WORKERS = 8
REQUIRE_GIL_DISABLED = os.environ.get("AGNARA_REQUIRE_GIL_DISABLED") == "1"


def _assert_expected_gil_state() -> None:
    if REQUIRE_GIL_DISABLED:
        assert bool(sysconfig.get_config_var("Py_GIL_DISABLED")), (
            "AGNARA_REQUIRE_GIL_DISABLED=1 requires a Py_GIL_DISABLED CPython build"
        )
        assert not sys._is_gil_enabled(), "the GIL was enabled during a free-threaded run"


class _SingletonHandle:
    def __init__(self, loop_id: int) -> None:
        self.loop_id = loop_id
        self.closed = False


class _InvocationHandle:
    def __init__(self, loop_id: int) -> None:
        self.loop_id = loop_id
        self.closed = False


class _SessionResource:
    def __init__(self) -> None:
        self.closed = False


class _LeaseResource:
    def __init__(self) -> None:
        self.closed = False


class _StringReceiptCodec:
    def encode(self, value: object, /) -> bytes:
        if not isinstance(value, str):
            raise TypeError(f"expected str receipt, got {type(value).__name__}")
        return value.encode("utf-8")

    def decode(self, payload: bytes, /) -> object:
        return payload.decode("utf-8")


def test_concurrent_capability_registration_freeze_and_snapshot_reads() -> None:
    _assert_expected_gil_state()
    registry = CapabilityRegistry()
    start_barrier = Barrier(WORKERS, timeout=10)
    read_barrier = Barrier(WORKERS, timeout=10)

    def register_worker(index: int) -> CapabilityId:
        _assert_expected_gil_state()
        cid = CapabilityId("concurrent", f"op_{index}")
        defn = CapabilityDefinition(id=cid, handler=lambda x=index: x)
        start_barrier.wait()
        registry.register(defn)
        return cid

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        reg_futures = [pool.submit(register_worker, i) for i in range(WORKERS)]
        registered = [future.result(timeout=10) for future in reg_futures]
        assert len(set(registered)) == WORKERS

        dup_defn = CapabilityDefinition(id=registered[0], handler=lambda: 0)
        try:
            registry.register(dup_defn)
        except DuplicateCapabilityError:
            pass
        else:
            raise AssertionError("expected DuplicateCapabilityError before freeze")

        snapshot = registry.freeze()

        def reader_worker(index: int) -> int:
            _assert_expected_gil_state()
            read_barrier.wait()
            assert len(snapshot) == WORKERS
            cid = CapabilityId("concurrent", f"op_{index}")
            assert snapshot[cid].id == cid
            try:
                registry.register(
                    CapabilityDefinition(
                        id=CapabilityId("concurrent", f"late_{index}"),
                        handler=int,
                    )
                )
            except RegistryFrozenError:
                return index
            raise AssertionError("expected RegistryFrozenError after freeze")

        read_futures = [pool.submit(reader_worker, i) for i in range(WORKERS)]
        outcomes = [future.result(timeout=10) for future in read_futures]
        assert outcomes == list(range(WORKERS))

    _assert_expected_gil_state()


def test_shared_compiled_plans_isolate_principals_policies_and_di_cleanup_across_threads() -> None:
    _assert_expected_gil_state()
    lifecycle_lock = Lock()
    lifecycle_by_worker: dict[int, list[str]] = {i: [] for i in range(WORKERS)}
    current_worker_by_loop: dict[int, int] = {}

    @provider(scope=Scope.SINGLETON)
    async def singleton_handle() -> AsyncIterator[_SingletonHandle]:
        loop_id = id(asyncio.get_running_loop())
        handle = _SingletonHandle(loop_id)
        with lifecycle_lock:
            worker_id = current_worker_by_loop[loop_id]
            lifecycle_by_worker[worker_id].append("singleton.open")
        try:
            yield handle
        finally:
            handle.closed = True
            with lifecycle_lock:
                lifecycle_by_worker[worker_id].append("singleton.close")

    @provider(scope=Scope.INVOCATION)
    async def invocation_handle(singleton: _SingletonHandle) -> AsyncIterator[_InvocationHandle]:
        loop_id = id(asyncio.get_running_loop())
        assert singleton.loop_id == loop_id and not singleton.closed
        handle = _InvocationHandle(loop_id)
        with lifecycle_lock:
            worker_id = current_worker_by_loop[loop_id]
            lifecycle_by_worker[worker_id].append("invocation.open")
        try:
            yield handle
        finally:
            handle.closed = True
            with lifecycle_lock:
                lifecycle_by_worker[worker_id].append("invocation.close")

    app = Agnara("orders")

    @app.capability(scopes=("orders:read",), output=str)
    def detail(
        order_id: str,
        context: ExecutionContext,
        singleton: _SingletonHandle,
        inv: _InvocationHandle,
    ) -> str:
        assert not singleton.closed and not inv.closed
        assert singleton.loop_id == inv.loop_id == id(asyncio.get_running_loop())
        return f"{context.principal.identity}:{order_id}"

    @app.capability(scopes=("orders:summary",), output=str)
    async def summary(
        order_id: str,
        invoker: CapabilityInvoker,
        inv: _InvocationHandle,
    ) -> str:
        assert not inv.closed
        child = await invoker.invoke(CapabilityId.parse("orders.detail"), {"order_id": order_id})
        assert isinstance(child, Success)
        return f"summary={child.value}"

    capabilities = app.compile()
    di_registry = DIRegistry()
    di_registry.bind(_SingletonHandle, singleton_handle)
    di_registry.bind(_InvocationHandle, invocation_handle)
    plans = [ExecutionPlan.compile(capabilities[cid], di_registry) for cid in capabilities]

    barrier = Barrier(WORKERS, timeout=10)

    def run_worker(worker_id: int) -> str:
        _assert_expected_gil_state()

        async def scenario() -> str:
            loop_id = id(asyncio.get_running_loop())
            with lifecycle_lock:
                current_worker_by_loop[loop_id] = worker_id
            container = DIContainer(di_registry)
            runtime = CapabilityRuntime(capabilities, plans, container)
            try:
                denied = await runtime.invoke_result(
                    ExecutionContext(
                        Invocation(
                            CapabilityId.parse("orders.summary"),
                            {"order_id": f"ord-{worker_id}"},
                            {},
                        ),
                        container,
                        principal=Principal(f"user-{worker_id}", scopes={"orders:read"}),
                    )
                )
                assert isinstance(denied, Failure) and denied.code is FailureCode.FORBIDDEN
                with lifecycle_lock:
                    assert lifecycle_by_worker[worker_id] == []

                authorized = await runtime.invoke_result(
                    ExecutionContext(
                        Invocation(
                            CapabilityId.parse("orders.summary"),
                            {"order_id": f"ord-{worker_id}"},
                            {},
                        ),
                        container,
                        principal=Principal(
                            f"user-{worker_id}",
                            scopes={"orders:summary", "orders:read"},
                        ),
                    )
                )
                assert isinstance(authorized, Success)
                return str(authorized.value)
            finally:
                await runtime.aclose()
                assert asyncio.all_tasks() == {asyncio.current_task()}

        barrier.wait()
        return asyncio.run(scenario())

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futures = [pool.submit(run_worker, i) for i in range(WORKERS)]
        results = [future.result(timeout=15) for future in futures]

    assert results == [f"summary=user-{i}:ord-{i}" for i in range(WORKERS)]
    for worker_id in range(WORKERS):
        assert lifecycle_by_worker[worker_id] == [
            "singleton.open",
            "invocation.open",
            "invocation.open",
            "invocation.close",
            "invocation.close",
            "singleton.close",
        ]
    _assert_expected_gil_state()


def test_cross_thread_deadlines_and_caller_cancellation_unwind_owned_resources() -> None:
    _assert_expected_gil_state()
    events_lock = Lock()
    events_by_worker: dict[int, list[str]] = {i: [] for i in range(WORKERS)}
    worker_by_loop: dict[int, int] = {}
    entered_by_loop: dict[int, asyncio.Event] = {}

    @provider(scope=Scope.SINGLETON)
    async def session_provider() -> AsyncIterator[_SessionResource]:
        loop_id = id(asyncio.get_running_loop())
        res = _SessionResource()
        with events_lock:
            wid = worker_by_loop[loop_id]
            events_by_worker[wid].append("session.open")
        try:
            yield res
        finally:
            res.closed = True
            with events_lock:
                events_by_worker[wid].append("session.close")

    @provider(scope=Scope.INVOCATION)
    async def lease_provider(session: _SessionResource) -> AsyncIterator[_LeaseResource]:
        assert not session.closed
        loop_id = id(asyncio.get_running_loop())
        lease = _LeaseResource()
        with events_lock:
            wid = worker_by_loop[loop_id]
            events_by_worker[wid].append("lease.open")
        try:
            yield lease
        finally:
            lease.closed = True
            with events_lock:
                events_by_worker[wid].append("lease.close")

    app = Agnara("work")

    @app.capability(output=str)
    async def wait_forever(mode: str, lease: _LeaseResource) -> str:
        assert not lease.closed
        loop_id = id(asyncio.get_running_loop())
        if mode == "cancel":
            entered_by_loop[loop_id].set()
        await asyncio.Event().wait()
        return "unreachable"

    capabilities = app.compile()
    di_registry = DIRegistry()
    di_registry.bind(_SessionResource, session_provider)
    di_registry.bind(_LeaseResource, lease_provider)
    plan = ExecutionPlan.compile(capabilities[CapabilityId.parse("work.wait_forever")], di_registry)
    barrier = Barrier(WORKERS, timeout=10)

    def run_worker(worker_id: int) -> None:
        _assert_expected_gil_state()

        async def scenario() -> None:
            loop = asyncio.get_running_loop()
            loop_id = id(loop)
            entered = asyncio.Event()
            with events_lock:
                worker_by_loop[loop_id] = worker_id
                entered_by_loop[loop_id] = entered

            container = DIContainer(di_registry)
            runtime = CapabilityRuntime(capabilities, [plan], container)
            try:
                timed_out = await runtime.invoke_result(
                    ExecutionContext(
                        Invocation(
                            plan.definition.id,
                            {"mode": "deadline"},
                            {},
                            deadline=loop.time() + 0.02,
                        ),
                        container,
                    )
                )
                assert isinstance(timed_out, Failure) and timed_out.code is FailureCode.TIMEOUT

                task = asyncio.create_task(
                    runtime.invoke_result(
                        ExecutionContext(
                            Invocation(plan.definition.id, {"mode": "cancel"}, {}),
                            container,
                        )
                    )
                )
                await asyncio.wait_for(entered.wait(), timeout=5)
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
                else:
                    raise AssertionError("expected CancelledError to propagate")
            finally:
                await runtime.aclose()
                assert asyncio.all_tasks() == {asyncio.current_task()}

        barrier.wait()
        asyncio.run(scenario())

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        for future in [pool.submit(run_worker, i) for i in range(WORKERS)]:
            future.result(timeout=15)

    for worker_id in range(WORKERS):
        assert events_by_worker[worker_id] == [
            "session.open",
            "lease.open",
            "lease.close",
            "lease.open",
            "lease.close",
            "session.close",
        ]
    _assert_expected_gil_state()


def test_shared_in_memory_idempotency_store_under_cross_thread_contention_and_abandonment() -> None:
    _assert_expected_gil_state()
    effect_lock = Lock()
    effects: list[str] = []
    should_fail = True

    app = Agnara("ledger")

    @app.capability(scopes=("ledger:write",), idempotent=True, output=str)
    def record_entry(entry_id: str) -> str:
        with effect_lock:
            if should_fail:
                raise RuntimeError("transient fault before commit")
            effects.append(entry_id)
            return f"committed:{entry_id}:{len(effects)}"

    cid = CapabilityId.parse("ledger.record_entry")
    capabilities = app.compile()
    di_registry = DIRegistry()
    plan = ExecutionPlan.compile(capabilities[cid], di_registry)
    store = InMemoryIdempotencyStore(max_entries=32)
    codec = _StringReceiptCodec()
    fp = hashlib.sha256(b"entry-1").digest()
    principal = Principal("operator-1", scopes={"ledger:write"})

    def invoke_once() -> tuple[Any, str]:
        _assert_expected_gil_state()

        async def _call() -> tuple[Any, str]:
            container = DIContainer(di_registry)
            runtime = CapabilityRuntime(capabilities, [plan], container)
            try:
                ctx = ExecutionContext(
                    Invocation(cid, {"entry_id": "entry-1"}, {}),
                    container,
                    principal=principal,
                    idempotency=IdempotencyInvocation(
                        IdempotencyScope(cid, principal.identity, "idem-key-1", fp),
                        store,
                        codec,
                        lease_ttl=30,
                        result_ttl=60,
                    ),
                )
                outcome = await runtime.invoke_result(ctx)
                return outcome, str(ctx.execution_id)
            finally:
                await runtime.aclose()

        return asyncio.run(_call())

    failed_outcome, _ = invoke_once()
    assert (
        isinstance(failed_outcome, Failure) and failed_outcome.code is FailureCode.INTERNAL_FAILURE
    )
    assert effects == []

    should_fail = False
    wave_barrier = Barrier(WORKERS, timeout=10)

    def race_worker(_index: int) -> tuple[Any, str]:
        wave_barrier.wait()
        return invoke_once()

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        wave_futures = [pool.submit(race_worker, i) for i in range(WORKERS)]
        wave = [future.result(timeout=15) for future in wave_futures]

    successes = [(outcome, eid) for outcome, eid in wave if isinstance(outcome, Success)]
    conflicts = [
        outcome
        for outcome, _ in wave
        if isinstance(outcome, Failure) and outcome.code is FailureCode.CONFLICT
    ]
    assert len(effects) == 1
    assert len(successes) >= 1
    assert len(successes) + len(conflicts) == WORKERS
    assert {outcome.value for outcome, _ in successes} == {"committed:entry-1:1"}

    replay_barrier = Barrier(WORKERS, timeout=10)

    def replay_worker(_index: int) -> tuple[Any, str]:
        replay_barrier.wait()
        return invoke_once()

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        replay_futures = [pool.submit(replay_worker, i) for i in range(WORKERS)]
        replays = [future.result(timeout=15) for future in replay_futures]

    assert len(effects) == 1
    assert all(
        isinstance(outcome, Success) and outcome.value == "committed:entry-1:1"
        for outcome, _ in replays
    )
    assert len({eid for _, eid in [*successes, *replays]}) == 1
    _assert_expected_gil_state()
