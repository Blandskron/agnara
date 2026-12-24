"""Smoke tests for the P315-05 free-threading concurrency benchmark."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

BENCH_PATH = Path(__file__).resolve().parents[2] / "benchmarks" / "free_threading_concurrency.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("free_threading_concurrency_bench", BENCH_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


bench = _load_module()


def test_run_benchmark_emits_expected_schema_and_correctness() -> None:
    record = bench.run_benchmark(
        thread_counts=(1, 2),
        iterations=8,
        samples=2,
        warmups=1,
        require_gil_disabled=False,
    )
    assert record["schema_version"] == 1
    assert record["benchmark"] == "agnara.free_threading.concurrency"
    assert set(record["results"]) == {
        "cpu_bound_checksum",
        "registry_snapshot_read",
        "shared_compiled_invoke",
        "di_resolution_concurrent",
        "idempotency_contention",
    }
    assert record["memory"]["frozen_registry_256_peak_bytes"] > 0
    for per_thread in record["results"].values():
        assert set(per_thread) == {"1", "2"}
        assert per_thread["1"]["speedup_vs_first_thread_count"] == pytest.approx(1.0)
        assert per_thread["2"]["total_operations_per_sample"] > 0


def test_require_gil_disabled_fails_when_gil_is_enabled() -> None:
    if not bench._gil_enabled():
        pytest.skip("interpreter is already running with GIL disabled")
    with pytest.raises(SystemExit, match="--require-gil-disabled failed"):
        bench.run_benchmark(
            thread_counts=(1,),
            iterations=2,
            samples=1,
            warmups=0,
            require_gil_disabled=True,
        )
