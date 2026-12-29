"""Run paired same-host benchmarks comparing two CPython interpreters.

Implements the P315-04 paired measurement harness specified in the 1.1.0
roadmap (https://github.com/Blandskron/agnara/blob/v1.1.0/ROADMAP.md):

- executes the six existing benchmark scripts under two explicit interpreters
  on the same host, OS and commit;
- rotates execution order across rounds (``AB``, ``BA``, ...) so drift and
  cache warmup bias do not always favor the same runtime;
- records exact interpreter build metadata, GIL state, optional JIT state,
  installed distribution snapshots and confound flags;
- preserves every raw JSON benchmark record alongside a paired median/ratio
  summary and an explicit list of missing workload coverage.

This script never edits ``docs/performance/budgets.json`` and makes no
support or speedup claim.
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import subprocess
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]

#: Workloads declared in P315-04 that do not yet have dedicated standalone
#: benchmarks. Recorded explicitly rather than silently substituted.
MISSING_WORKLOAD_COVERAGE: tuple[dict[str, str], ...] = (
    {
        "area": "schema_validation_standalone",
        "detail": (
            "No dedicated microbenchmark isolates Pydantic, msgspec and stdlib "
            "dataclass schema adapters outside HTTP request handling."
        ),
    },
    {
        "area": "cold_process_and_cli_startup",
        "detail": (
            "No benchmark measures cold-start subprocess import time for "
            "`agnara` or `agnara-cli`; `runtime_paths.py` measures in-process "
            "registration, freeze and compilation only."
        ),
    },
    {
        "area": "http_streaming_sse",
        "detail": (
            "`http_frameworks.py` measures single JSON request/response only; "
            "in-process streaming SSE and WebSocket HTTP benchmarks are not yet "
            "included."
        ),
    },
)

#: Inline probe executed under each target interpreter so build, GIL, JIT and
#: distribution versions reflect the exact runtime being benchmarked.
_PROBE_CODE = r"""
import importlib.metadata as md
import json
import os
import platform
import sys
import sysconfig

jit = getattr(sys, "_jit", None)


def _jit_flag(name: str) -> bool | None:
    func = getattr(jit, name, None)
    return bool(func()) if callable(func) else None


distributions = sorted(
    (
        (dist.metadata["Name"].lower().replace("_", "-"), dist.version)
        for dist in md.distributions()
        if dist.metadata.get("Name")
    )
)
payload = {
    "executable": sys.executable,
    "implementation": platform.python_implementation(),
    "version": platform.python_version(),
    "major_minor": f"{sys.version_info.major}.{sys.version_info.minor}",
    "full_version": sys.version,
    "build": list(platform.python_build()),
    "compiler": platform.python_compiler(),
    "platform": platform.platform(),
    "machine": platform.machine(),
    "processor": platform.processor(),
    "cpu_count": os.cpu_count(),
    "py_gil_disabled": bool(sysconfig.get_config_var("Py_GIL_DISABLED")),
    "gil_enabled": bool(sys._is_gil_enabled()) if hasattr(sys, "_is_gil_enabled") else True,
    "jit_available": _jit_flag("is_available"),
    "jit_enabled": _jit_flag("is_enabled"),
    "jit_active": _jit_flag("is_active"),
    "distributions": dict(distributions),
}
print(json.dumps(payload))
"""


@dataclass(frozen=True, slots=True)
class WorkloadSpec:
    """One existing benchmark script and its full vs quick invocation args."""

    name: str
    script: str
    full_args: tuple[str, ...]
    quick_args: tuple[str, ...]


WORKLOADS: tuple[WorkloadSpec, ...] = (
    WorkloadSpec(
        name="runtime_paths",
        script="benchmarks/runtime_paths.py",
        full_args=("--iterations", "2000", "--samples", "7", "--warmups", "2", "--json"),
        quick_args=("--iterations", "20", "--samples", "2", "--warmups", "1", "--json"),
    ),
    WorkloadSpec(
        name="runtime_invocation",
        script="benchmarks/runtime_invocation.py",
        full_args=("--iterations", "10000", "--samples", "7", "--warmups", "2", "--json"),
        quick_args=("--iterations", "50", "--samples", "2", "--warmups", "1", "--json"),
    ),
    WorkloadSpec(
        name="http_frameworks",
        script="benchmarks/http_frameworks.py",
        full_args=("--iterations", "2000", "--samples", "9", "--warmups", "2", "--json"),
        quick_args=("--iterations", "20", "--samples", "2", "--warmups", "1", "--json"),
    ),
    WorkloadSpec(
        name="mcp_tool_invocation",
        script="benchmarks/mcp_tool_invocation.py",
        full_args=("--iterations", "1000", "--samples", "9", "--warmups", "2", "--json"),
        quick_args=("--iterations", "10", "--samples", "2", "--warmups", "1", "--json"),
    ),
    WorkloadSpec(
        name="telemetry_overhead",
        script="benchmarks/telemetry_overhead.py",
        full_args=("--iterations", "20000", "--samples", "9", "--warmups", "3", "--json"),
        quick_args=("--iterations", "50", "--samples", "2", "--warmups", "1", "--json"),
    ),
    WorkloadSpec(
        name="frozen_value_type_memory",
        script="benchmarks/frozen_value_type_memory.py",
        full_args=("--count", "10000", "--trials", "5"),
        quick_args=("--count", "200", "--trials", "2"),
    ),
)


def build_schedule(
    workloads: Sequence[WorkloadSpec],
    *,
    baseline_label: str,
    candidate_label: str,
    rounds: int,
) -> list[tuple[int, str, str]]:
    """Build rotated ``(round_index, workload_name, label)`` run order.

    Even-numbered rounds run baseline before candidate; odd-numbered rounds
    reverse the order so thermal or cache drift does not bias one runtime.
    """
    if rounds < 1:
        raise ValueError("rounds must be >= 1")
    schedule: list[tuple[int, str, str]] = []
    for round_index in range(rounds):
        order = (
            (baseline_label, candidate_label)
            if round_index % 2 == 0
            else (candidate_label, baseline_label)
        )
        for workload in workloads:
            for label in order:
                schedule.append((round_index + 1, workload.name, label))
    return schedule


def find_distribution_confounds(
    baseline: Mapping[str, str],
    candidate: Mapping[str, str],
) -> list[dict[str, str | None]]:
    """Return every distribution that differs or exists in only one environment."""
    confounds: list[dict[str, str | None]] = []
    for name in sorted(set(baseline) | set(candidate)):
        left = baseline.get(name)
        right = candidate.get(name)
        if left != right:
            confounds.append({"package": name, "baseline": left, "candidate": right})
    return confounds


def extract_metrics(workload_name: str, record: Mapping[str, Any]) -> dict[str, float]:
    """Extract scalar summary metrics (lower is better) from one raw JSON record."""
    metrics: dict[str, float] = {}

    if workload_name == "runtime_paths":
        for scenario, data in record.get("results", {}).items():
            summary = data.get("summary_ns_per_operation", {})
            if "median" in summary:
                metrics[f"latency_ns.{scenario}"] = float(summary["median"])
        for size, data in record.get("registration", {}).items():
            if "median_ns_per_capability" in data:
                metrics[f"registration_ns_per_cap.{size}"] = float(data["median_ns_per_capability"])
        for size, data in record.get("startup", {}).items():
            if "median_ns_per_capability" in data:
                metrics[f"compile_ns_per_cap.{size}"] = float(data["median_ns_per_capability"])
            if "peak_bytes_per_capability" in data:
                metrics[f"compile_peak_bytes_per_cap.{size}"] = float(
                    data["peak_bytes_per_capability"]
                )
        for key in ("registration_scaling_ratio", "startup_scaling_ratio"):
            if key in record and record[key] is not None:
                metrics[key] = float(record[key])
        return metrics

    if workload_name in {"runtime_invocation", "telemetry_overhead"}:
        for scenario, data in record.get("results", {}).items():
            summary = data.get("summary_ns_per_operation", {})
            if "median" in summary:
                metrics[f"latency_ns.{scenario}"] = float(summary["median"])
        return metrics

    if workload_name == "http_frameworks":
        for scenario, data in record.get("results", {}).items():
            summary = data.get("summary_ns_per_request", {})
            if "median" in summary:
                metrics[f"latency_ns.{scenario}"] = float(summary["median"])
        return metrics

    if workload_name == "mcp_tool_invocation":
        for boundary, scenarios in record.get("results", {}).items():
            if not isinstance(scenarios, Mapping):
                continue
            for scenario, data in scenarios.items():
                summary = data.get("summary_ns_per_call", {})
                if "median" in summary:
                    metrics[f"latency_ns.{boundary}.{scenario}"] = float(summary["median"])
        return metrics

    if workload_name == "frozen_value_type_memory":
        for key in ("slotted_bytes", "dict_backed_bytes", "slotted_fraction"):
            if key in record and record[key] is not None:
                metrics[key] = float(record[key])
        return metrics

    raise ValueError(f"unknown workload {workload_name!r}")


def compare_metric_samples(
    baseline_samples: Mapping[str, Sequence[float]],
    candidate_samples: Mapping[str, Sequence[float]],
) -> dict[str, dict[str, float | list[float] | None]]:
    """Compute paired median, ratio (candidate/baseline) and delta percentage."""
    compared: dict[str, dict[str, float | list[float] | None]] = {}
    for metric in sorted(set(baseline_samples) | set(candidate_samples)):
        base_vals = [float(v) for v in baseline_samples.get(metric, ())]
        cand_vals = [float(v) for v in candidate_samples.get(metric, ())]
        base_med = statistics.median(base_vals) if base_vals else None
        cand_med = statistics.median(cand_vals) if cand_vals else None
        ratio: float | None = None
        delta_pct: float | None = None
        if base_med is not None and cand_med is not None and base_med != 0:
            ratio = cand_med / base_med
            delta_pct = (ratio - 1.0) * 100.0
        compared[metric] = {
            "baseline_samples": base_vals,
            "candidate_samples": cand_vals,
            "baseline_median": base_med,
            "candidate_median": cand_med,
            "candidate_over_baseline": ratio,
            "delta_percent": delta_pct,
        }
    return compared


def _git_commit() -> str:
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def _probe_interpreter(python_exe: str) -> dict[str, Any]:
    result = subprocess.run(
        [python_exe, "-c", _PROBE_CODE],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return dict(json.loads(result.stdout))


def _run_workload(
    python_exe: str,
    workload: WorkloadSpec,
    *,
    quick: bool,
    raw_path: Path,
) -> tuple[dict[str, Any], list[str], int]:
    args = workload.quick_args if quick else workload.full_args
    command = [python_exe, str(ROOT / workload.script), *args]
    result = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
        env={**os.environ, "PYTHONUTF8": "1"},
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"{workload.name} failed (rc={result.returncode}) under {python_exe}:\n"
            f"STDERR:\n{result.stderr}\nSTDOUT:\n{result.stdout}"
        )
    record = dict(json.loads(result.stdout))
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    raw_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return record, command, result.returncode


def _parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-python", required=True, help="baseline Python executable")
    parser.add_argument("--candidate-python", required=True, help="candidate Python executable")
    parser.add_argument("--baseline-label", default="cpython-3.14")
    parser.add_argument("--candidate-label", default="cpython-3.15")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--rounds", type=int, default=2)
    parser.add_argument(
        "--workloads",
        nargs="+",
        choices=[w.name for w in WORKLOADS],
        default=[w.name for w in WORKLOADS],
        help="subset of benchmark workloads to execute",
    )
    parser.add_argument(
        "--quick",
        action="store_true",
        help="use tiny iteration counts for smoke-testing the harness",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(argv)
    if args.rounds < 1:
        raise SystemExit("--rounds must be >= 1")

    selected_map = {w.name: w for w in WORKLOADS if w.name in set(args.workloads)}
    selected = [w for w in WORKLOADS if w.name in selected_map]
    output_dir: Path = args.output_dir
    raw_dir = output_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    baseline_meta = _probe_interpreter(args.baseline_python)
    candidate_meta = _probe_interpreter(args.candidate_python)
    confounds = find_distribution_confounds(
        baseline_meta["distributions"],
        candidate_meta["distributions"],
    )

    executables = {
        args.baseline_label: args.baseline_python,
        args.candidate_label: args.candidate_python,
    }
    schedule = build_schedule(
        selected,
        baseline_label=args.baseline_label,
        candidate_label=args.candidate_label,
        rounds=args.rounds,
    )

    per_workload_samples: dict[str, dict[str, dict[str, list[float]]]] = {
        w.name: {args.baseline_label: {}, args.candidate_label: {}} for w in selected
    }
    raw_runs: list[dict[str, Any]] = []

    for round_index, workload_name, label in schedule:
        workload = selected_map[workload_name]
        raw_path = raw_dir / f"{workload_name}-r{round_index}-{label}.json"
        record, command, rc = _run_workload(
            executables[label],
            workload,
            quick=args.quick,
            raw_path=raw_path,
        )
        extracted = extract_metrics(workload_name, record)
        bucket = per_workload_samples[workload_name][label]
        for metric, value in extracted.items():
            bucket.setdefault(metric, []).append(value)
        raw_runs.append(
            {
                "round": round_index,
                "workload": workload_name,
                "label": label,
                "command": command,
                "return_code": rc,
                "raw_file": str(raw_path.relative_to(output_dir)),
            }
        )

    paired_comparison = {
        w.name: compare_metric_samples(
            per_workload_samples[w.name][args.baseline_label],
            per_workload_samples[w.name][args.candidate_label],
        )
        for w in selected
    }

    summary = {
        "schema_version": 1,
        "recorded_at_utc": datetime.now(UTC).isoformat(),
        "commit": _git_commit(),
        "quick_smoke": bool(args.quick),
        "rounds": args.rounds,
        "baseline_label": args.baseline_label,
        "candidate_label": args.candidate_label,
        "environments": {
            args.baseline_label: baseline_meta,
            args.candidate_label: candidate_meta,
        },
        "confounded": bool(confounds),
        "distribution_confounds": confounds,
        "memory_measurement_method": "tracemalloc (retained compile snapshot and holding list)",
        "missing_workload_coverage": list(MISSING_WORKLOAD_COVERAGE),
        "raw_runs": raw_runs,
        "paired_comparison": paired_comparison,
    }
    summary_path = output_dir / "summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {summary_path} ({len(raw_runs)} raw runs, confounded={summary['confounded']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
