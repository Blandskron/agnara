"""Unit tests for the paired CPython 3.14 vs 3.15 benchmark harness."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "run_python_315_benchmarks.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("run_python_315_benchmarks", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


harness = _load_module()


def test_schedule_rotates_runtime_order_across_rounds() -> None:
    selected = harness.WORKLOADS[:2]
    schedule = harness.build_schedule(
        selected,
        baseline_label="cpython-3.14",
        candidate_label="cpython-3.15",
        rounds=2,
    )
    assert schedule == [
        (1, "runtime_paths", "cpython-3.14"),
        (1, "runtime_paths", "cpython-3.15"),
        (1, "runtime_invocation", "cpython-3.14"),
        (1, "runtime_invocation", "cpython-3.15"),
        (2, "runtime_paths", "cpython-3.15"),
        (2, "runtime_paths", "cpython-3.14"),
        (2, "runtime_invocation", "cpython-3.15"),
        (2, "runtime_invocation", "cpython-3.14"),
    ]


def test_schedule_rejects_non_positive_rounds() -> None:
    with pytest.raises(ValueError, match="rounds must be >= 1"):
        harness.build_schedule(
            harness.WORKLOADS[:1],
            baseline_label="a",
            candidate_label="b",
            rounds=0,
        )


def test_find_distribution_confounds_reports_differences_only() -> None:
    baseline = {"agnara": "1.0.4", "starlette": "1.6.0", "only-base": "1.0"}
    candidate = {"agnara": "1.0.4", "starlette": "1.6.1", "only-cand": "2.0"}
    assert harness.find_distribution_confounds(baseline, candidate) == [
        {"package": "only-base", "baseline": "1.0", "candidate": None},
        {"package": "only-cand", "baseline": None, "candidate": "2.0"},
        {"package": "starlette", "baseline": "1.6.0", "candidate": "1.6.1"},
    ]


def test_extract_metrics_covers_all_six_benchmark_schemas() -> None:
    assert harness.extract_metrics(
        "runtime_paths",
        {
            "results": {"compiled_invoke": {"summary_ns_per_operation": {"median": 100.0}}},
            "registration": {"100": {"median_ns_per_capability": 50.0}},
            "startup": {
                "100": {
                    "median_ns_per_capability": 200.0,
                    "peak_bytes_per_capability": 2694.5,
                }
            },
            "registration_scaling_ratio": 1.05,
            "startup_scaling_ratio": 0.92,
        },
    ) == {
        "latency_ns.compiled_invoke": 100.0,
        "registration_ns_per_cap.100": 50.0,
        "compile_ns_per_cap.100": 200.0,
        "compile_peak_bytes_per_cap.100": 2694.5,
        "registration_scaling_ratio": 1.05,
        "startup_scaling_ratio": 0.92,
    }
    assert harness.extract_metrics(
        "runtime_invocation",
        {"results": {"direct": {"summary_ns_per_operation": {"median": 10.0}}}},
    ) == {"latency_ns.direct": 10.0}
    assert harness.extract_metrics(
        "telemetry_overhead",
        {"results": {"baseline": {"summary_ns_per_operation": {"median": 12.0}}}},
    ) == {"latency_ns.baseline": 12.0}
    assert harness.extract_metrics(
        "http_frameworks",
        {"results": {"agnara_http": {"summary_ns_per_request": {"median": 500.0}}}},
    ) == {"latency_ns.agnara_http": 500.0}
    assert harness.extract_metrics(
        "mcp_tool_invocation",
        {"results": {"client": {"agnara_mcp_async": {"summary_ns_per_call": {"median": 800.0}}}}},
    ) == {"latency_ns.client.agnara_mcp_async": 800.0}
    assert harness.extract_metrics(
        "frozen_value_type_memory",
        {"slotted_bytes": 100, "dict_backed_bytes": 200, "slotted_fraction": 0.5},
    ) == {"slotted_bytes": 100.0, "dict_backed_bytes": 200.0, "slotted_fraction": 0.5}


def test_compare_metric_samples_computes_median_ratio_and_delta() -> None:
    compared = harness.compare_metric_samples(
        {"latency_ns.compiled_invoke": [100.0, 120.0]},
        {"latency_ns.compiled_invoke": [90.0, 108.0]},
    )
    entry = compared["latency_ns.compiled_invoke"]
    assert entry["baseline_median"] == 110.0
    assert entry["candidate_median"] == 99.0
    assert entry["candidate_over_baseline"] == pytest.approx(0.9)
    assert entry["delta_percent"] == pytest.approx(-10.0)


def test_compare_metric_samples_handles_zero_baseline_safely() -> None:
    compared = harness.compare_metric_samples(
        {"m": [0.0]},
        {"m": [5.0]},
    )
    assert compared["m"]["candidate_over_baseline"] is None
    assert compared["m"]["delta_percent"] is None
