"""Measure multi-threaded core concurrency under conventional and free-threaded CPython.

Implements the multi-threaded workload suite for **P315-05** of the 1.1.0
roadmap (https://github.com/Blandskron/agnara/blob/v1.1.0/ROADMAP.md).
Uses only the Python standard library and ``agnara`` core so it runs
identically on conventional CPython 3.15 and clean-room free-threaded 3.15t
(``-X gil=0``).

Respects Agnara's lifecycle invariant: immutable compiled capability/plan
snapshots, frozen registries and ``InMemoryIdempotencyStore`` are shared across
threads, while every worker thread owns its event loop, ``DIContainer`` and
``CapabilityRuntime``.

Every worker thread records ``sys._is_gil_enabled()`` so any unexpected GIL
re-enablement is visible in the raw JSON record.
"""

from __future__ import annotations

import argparse
import asyncio
import gc
import hashlib
import json
import os
import platform
import statistics
import subprocess
import sys
import sysconfig
import time
import tracemalloc
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from threading import Barrier, Lock
from typing import Any

from agnara import Agnara, CapabilityId, Principal
from agnara.capability import CapabilityRegistry
from agnara.di import DIContainer, DIRegistry, Scope, provider
from agnara.execution import (
    CapabilityRuntime,
    ExecutionContext,
    ExecutionPlan,
    IdempotencyInvocation,
    IdempotencyScope,
    InMemoryIdempotencyStore,
    Invocation,
    Success,
)

SCHEMA_VERSION = 1


class _StringReceiptCodec:
    def encode(self, value: object, /) -> bytes:
        if not isinstance(value, str):
            raise TypeError(f"expected str receipt, got {type(value).__name__}")
        return value.encode("utf-8")

    def decode(self, payload: bytes, /) -> object:
        return payload.decode("utf-8")


class _DepA:
    def __init__(self, value: int) -> None:
        self.value = value


class _DepB:
    def __init__(self, value: int) -> None:
        self.value = value


class _DepC:
    def __init__(self, value: int) -> None:
        self.value = value


class _DepD:
    def __init__(self, value: int) -> None:
        self.value = value


class _DepE:
    def __init__(self, value: int) -> None:
        self.value = value


def _positive_int(raw: str) -> int:
    value = int(raw)
    if value < 1:
        raise argparse.ArgumentTypeError("value must be >= 1")
    return value


def _gil_enabled() -> bool:
    return bool(sys._is_gil_enabled()) if hasattr(sys, "_is_gil_enabled") else True


def _git_commit() -> str:
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def _environment(*, require_gil_disabled: bool) -> dict[str, Any]:
    py_gil_disabled = bool(sysconfig.get_config_var("Py_GIL_DISABLED"))
    gil_now = _gil_enabled()
    if require_gil_disabled and (not py_gil_disabled or gil_now):
        raise SystemExit(
            f"--require-gil-disabled failed: Py_GIL_DISABLED={py_gil_disabled}, "
            f"gil_enabled={gil_now}"
        )
    return {
        "implementation": platform.python_implementation(),
        "python_version": platform.python_version(),
        "python_build": list(platform.python_build()),
        "python_compiler": platform.python_compiler(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cpu_count": os.cpu_count(),
        "py_gil_disabled": py_gil_disabled,
        "gil_enabled": gil_now,
    }


def _summary(values: Sequence[float]) -> dict[str, float]:
    return {
        "minimum": float(min(values)),
        "maximum": float(max(values)),
        "mean": float(statistics.fmean(values)),
        "median": float(statistics.median(values)),
        "stdev": float(statistics.stdev(values)) if len(values) > 1 else 0.0,
    }


def _run_barrier_scenario(
    *,
    threads: int,
    iterations: int,
    samples: int,
    warmups: int,
    worker_fn: Callable[[int, int], tuple[int, bool]],
) -> dict[str, Any]:
    """Time a barrier-synchronized workload across ``threads`` OS threads."""
    observed_gil: list[bool] = []
    gil_lock = Lock()
    elapsed_samples: list[int] = []

    def execute_batch() -> int:
        batch_start = 0

        def _mark_start() -> None:
            nonlocal batch_start
            batch_start = time.perf_counter_ns()

        barrier = Barrier(threads, action=_mark_start, timeout=30)

        def wrapped(worker_id: int) -> int:
            gil_state = _gil_enabled()
            with gil_lock:
                observed_gil.append(gil_state)
            barrier.wait()
            checksum, ok = worker_fn(worker_id, iterations)
            if not ok:
                raise AssertionError(f"correctness check failed in worker {worker_id}")
            return checksum

        with ThreadPoolExecutor(max_workers=threads) as pool:
            futures = [pool.submit(wrapped, wid) for wid in range(threads)]
            checksums = [f.result(timeout=120) for f in futures]
            elapsed = time.perf_counter_ns() - batch_start
        if len(checksums) != threads:
            raise AssertionError("unexpected worker count")
        return elapsed

    for _ in range(warmups):
        execute_batch()

    gc_was_enabled = gc.isenabled()
    gc.collect()
    gc.disable()
    try:
        for _ in range(samples):
            elapsed_samples.append(execute_batch())
    finally:
        if gc_was_enabled:
            gc.enable()

    total_ops = threads * iterations
    ns_per_op = [elapsed / total_ops for elapsed in elapsed_samples]
    ops_per_sec = [total_ops / (elapsed / 1e9) for elapsed in elapsed_samples]
    return {
        "threads": threads,
        "iterations_per_thread": iterations,
        "total_operations_per_sample": total_ops,
        "elapsed_ns": elapsed_samples,
        "ns_per_operation": ns_per_op,
        "summary_ns_per_operation": _summary(ns_per_op),
        "summary_ops_per_sec": _summary(ops_per_sec),
        "worker_gil_enabled_all_false": all(not state for state in observed_gil),
        "worker_gil_enabled_any_true": any(observed_gil),
    }


def _cpu_worker(_worker_id: int, iterations: int) -> tuple[int, bool]:
    acc = 0
    for i in range(iterations):
        acc = (acc * 1103515245 + i + 12345) & 0x7FFFFFFF
    return acc, acc >= 0


def _build_shared_runtime() -> tuple[Any, dict[CapabilityId, Any], list[Any], DIRegistry]:
    app = Agnara("bench")

    @app.capability(scopes=("bench:run",), output=int)
    async def compute(value: int) -> int:
        return value + 1

    @app.capability(scopes=("bench:run",), output=int)
    async def with_di(
        value: int,
        a: _DepA,
        b: _DepB,
        c: _DepC,
        d: _DepD,
        e: _DepE,
    ) -> int:
        return value + a.value + b.value + c.value + d.value + e.value

    @app.capability(scopes=("bench:write",), idempotent=True, output=str)
    def record(entry_id: str) -> str:
        return f"ok:{entry_id}"

    capabilities = app.compile()
    di_registry = DIRegistry()

    @provider(scope=Scope.INVOCATION)
    def _dep_a() -> _DepA:
        return _DepA(1)

    @provider(scope=Scope.INVOCATION)
    def _dep_b() -> _DepB:
        return _DepB(2)

    @provider(scope=Scope.INVOCATION)
    def _dep_c() -> _DepC:
        return _DepC(3)

    @provider(scope=Scope.INVOCATION)
    def _dep_d() -> _DepD:
        return _DepD(4)

    @provider(scope=Scope.INVOCATION)
    def _dep_e() -> _DepE:
        return _DepE(5)

    di_registry.bind(_DepA, _dep_a)
    di_registry.bind(_DepB, _dep_b)
    di_registry.bind(_DepC, _dep_c)
    di_registry.bind(_DepD, _dep_d)
    di_registry.bind(_DepE, _dep_e)
    plans = [ExecutionPlan.compile(capabilities[cid], di_registry) for cid in capabilities]
    return app, capabilities, plans, di_registry


def _build_frozen_registry(
    size: int = 64,
) -> tuple[CapabilityRegistry, Any, tuple[CapabilityId, ...]]:
    app = Agnara("snap")
    ids: list[CapabilityId] = []
    for idx in range(size):
        name = f"cap_{idx}"

        @app.capability(name=name, output=int)
        def _handler(value: int, offset: int = idx) -> int:
            return value + offset

        ids.append(CapabilityId.parse(f"snap.{name}"))
    registry = CapabilityRegistry()
    for definition in app.compile().values():
        registry.register(definition)
    snapshot = registry.freeze()
    return registry, snapshot, tuple(ids)


def run_benchmark(
    *,
    thread_counts: Sequence[int],
    iterations: int,
    samples: int,
    warmups: int,
    require_gil_disabled: bool,
) -> dict[str, Any]:
    env_before = _environment(require_gil_disabled=require_gil_disabled)
    _, capabilities, plans, di_registry = _build_shared_runtime()
    registry, snapshot, reg_ids = _build_frozen_registry()
    cid_compute = CapabilityId.parse("bench.compute")
    cid_di = CapabilityId.parse("bench.with_di")
    cid_record = CapabilityId.parse("bench.record")
    principal_run = Principal("bench-runner", scopes={"bench:run"})
    principal_write = Principal("bench-writer", scopes={"bench:write"})
    codec = _StringReceiptCodec()
    fingerprint = hashlib.sha256(b"bench-entry").digest()
    store = InMemoryIdempotencyStore(max_entries=1024)

    def registry_worker(_worker_id: int, iters: int) -> tuple[int, bool]:
        count = len(reg_ids)
        found = 0
        for i in range(iters):
            if snapshot.get(reg_ids[i % count]) is not None:
                found += 1
        return found, found == iters

    def compiled_worker(worker_id: int, iters: int) -> tuple[int, bool]:
        async def _run() -> int:
            container = DIContainer(di_registry)
            runtime = CapabilityRuntime(capabilities, plans, container)
            total = 0
            try:
                for i in range(iters):
                    outcome = await runtime.invoke_result(
                        ExecutionContext(
                            Invocation(cid_compute, {"value": worker_id + i}, {}),
                            container,
                            principal=principal_run,
                        )
                    )
                    if not isinstance(outcome, Success):
                        raise AssertionError(f"unexpected outcome: {outcome!r}")
                    total += int(outcome.value)
                return total
            finally:
                await runtime.aclose()

        total = asyncio.run(_run())
        return total, total > 0

    def di_worker(worker_id: int, iters: int) -> tuple[int, bool]:
        async def _run() -> int:
            container = DIContainer(di_registry)
            runtime = CapabilityRuntime(capabilities, plans, container)
            total = 0
            try:
                for i in range(iters):
                    outcome = await runtime.invoke_result(
                        ExecutionContext(
                            Invocation(cid_di, {"value": worker_id + i}, {}),
                            container,
                            principal=principal_run,
                        )
                    )
                    if not isinstance(outcome, Success):
                        raise AssertionError(f"unexpected outcome: {outcome!r}")
                    total += int(outcome.value)
                return total
            finally:
                await runtime.aclose()

        total = asyncio.run(_run())
        return total, total > 0

    def idempotency_worker(worker_id: int, iters: int) -> tuple[int, bool]:
        async def _run() -> int:
            container = DIContainer(di_registry)
            runtime = CapabilityRuntime(capabilities, plans, container)
            ok_count = 0
            try:
                for i in range(iters):
                    key = f"k-{worker_id}-{i % 8}"
                    outcome = await runtime.invoke_result(
                        ExecutionContext(
                            Invocation(cid_record, {"entry_id": key}, {}),
                            container,
                            principal=principal_write,
                            idempotency=IdempotencyInvocation(
                                IdempotencyScope(
                                    cid_record, principal_write.identity, key, fingerprint
                                ),
                                store,
                                codec,
                                lease_ttl=30,
                                result_ttl=60,
                            ),
                        )
                    )
                    if not isinstance(outcome, Success):
                        raise AssertionError(f"unexpected outcome: {outcome!r}")
                    ok_count += 1
                return ok_count
            finally:
                await runtime.aclose()

        count = asyncio.run(_run())
        return count, count == iters

    scenarios: dict[str, dict[str, Any]] = {}
    scenario_specs: tuple[tuple[str, int, Callable[[int, int], tuple[int, bool]]], ...] = (
        ("cpu_bound_checksum", iterations * 1000, _cpu_worker),
        ("registry_snapshot_read", iterations * 250, registry_worker),
        ("shared_compiled_invoke", iterations, compiled_worker),
        ("di_resolution_concurrent", iterations, di_worker),
        ("idempotency_contention", max(1, iterations // 4), idempotency_worker),
    )

    for name, scaled_iters, fn in scenario_specs:
        per_thread: dict[str, dict[str, Any]] = {}
        base_ops: float | None = None
        for tc in thread_counts:
            result = _run_barrier_scenario(
                threads=tc,
                iterations=scaled_iters,
                samples=samples,
                warmups=warmups,
                worker_fn=fn,
            )
            ops = result["summary_ops_per_sec"]["median"]
            if tc == thread_counts[0]:
                base_ops = ops
            result["speedup_vs_first_thread_count"] = (
                (ops / base_ops) if base_ops and base_ops > 0 else None
            )
            per_thread[str(tc)] = result
        scenarios[name] = per_thread

    gc.collect()
    tracemalloc.start()
    snapshot_registry, _, _ = _build_frozen_registry(size=256)
    current_bytes, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    assert snapshot_registry.is_frozen
    assert registry.is_frozen

    env_after = _environment(require_gil_disabled=require_gil_disabled)
    return {
        "schema_version": SCHEMA_VERSION,
        "benchmark": "agnara.free_threading.concurrency",
        "recorded_at_utc": datetime.now(UTC).isoformat(),
        "git": {"commit": _git_commit()},
        "config": {
            "thread_counts": list(thread_counts),
            "iterations": iterations,
            "samples": samples,
            "warmups": warmups,
            "require_gil_disabled": require_gil_disabled,
        },
        "environment": env_before,
        "gil_enabled_after": env_after["gil_enabled"],
        "memory": {
            "method": "tracemalloc",
            "frozen_registry_256_current_bytes": current_bytes,
            "frozen_registry_256_peak_bytes": peak_bytes,
        },
        "results": scenarios,
    }


def _parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--threads", nargs="+", type=_positive_int, default=[1, 2, 4])
    parser.add_argument("--iterations", type=_positive_int, default=400)
    parser.add_argument("--samples", type=_positive_int, default=5)
    parser.add_argument("--warmups", type=_positive_int, default=1)
    parser.add_argument("--require-gil-disabled", action="store_true")
    parser.add_argument("--json", action="store_true", help="emit complete JSON record")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(argv)
    record = run_benchmark(
        thread_counts=tuple(args.threads),
        iterations=args.iterations,
        samples=args.samples,
        warmups=args.warmups,
        require_gil_disabled=bool(args.require_gil_disabled),
    )
    if args.json:
        print(json.dumps(record, indent=2, sort_keys=True))
    else:
        env = record["environment"]
        print(
            f"python={env['python_version']} py_gil_disabled={env['py_gil_disabled']} "
            f"gil_enabled={env['gil_enabled']}->{record['gil_enabled_after']}"
        )
        for name, per_thread in record["results"].items():
            for tc, metrics in per_thread.items():
                ops = metrics["summary_ops_per_sec"]["median"]
                ns = metrics["summary_ns_per_operation"]["median"]
                spd = metrics["speedup_vs_first_thread_count"]
                print(
                    f"  {name} threads={tc}: {ns:,.1f} ns/op | {ops:,.0f} ops/s "
                    f"| speedup={spd:.2f}x"
                )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
