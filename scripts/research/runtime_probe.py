"""Observe fresh processes and individual calls. No CI thresholds or network I/O."""

from __future__ import annotations

import argparse
import asyncio
import gc
import json
import logging
import platform
import subprocess
import sys
from importlib.metadata import version
from math import ceil
from time import perf_counter_ns, process_time_ns

from agnara import Agnara, StandardSchemaAdapter
from agnara.di import DIContainer, DIRegistry
from agnara.execution import (
    ExecutionContext,
    ExecutionPlan,
    Failure,
    FailureCode,
    Invocation,
    Success,
    invoke_result,
)


def percentiles(samples: list[int]) -> dict[str, int]:
    """Nearest ranks of individual observations in nanoseconds."""
    values = sorted(samples)
    if not values:
        raise ValueError("at least one sample required")
    return {f"p{p}": values[ceil(len(values) * p / 100) - 1] for p in (50, 95, 99)}


def fresh_processes(rounds: int) -> dict[str, list[int]]:
    """Rotate order. Record process wall time and the child's import separately."""
    child = (
        "import time; start = time.perf_counter_ns(); import agnara; "
        "print(time.perf_counter_ns() - start)"
    )
    cases = [
        ("empty", ["-c", "pass"]),
        ("core", ["-c", child]),
        ("cli_help", ["-m", "agnara_cli", "--help"]),
    ]
    observations: dict[str, list[int]] = {"import_only": [], **{key: [] for key, _ in cases}}
    for index in range(rounds):
        offset = index % len(cases)
        for key, args in cases[offset:] + cases[:offset]:
            start = perf_counter_ns()
            result = subprocess.run(
                [sys.executable, "-I", *args], capture_output=True, check=True, timeout=30
            )
            observations[key].append(perf_counter_ns() - start)
            if key == "core":
                observations["import_only"].append(int(result.stdout))
            if key == "cli_help" and b"agnara" not in result.stdout:
                raise RuntimeError("missing CLI help")
    return observations


async def warm_calls(count: int, warmup: int) -> dict[str, object]:
    """Probe one caller, one loop, a compiled plan and a fresh context per call."""
    app = Agnara("probe")

    @app.capability(output=int)
    async def increment(value: int) -> int:
        if value < 0:
            raise RuntimeError("controlled fixture failure")
        return value + 1

    registry = DIRegistry()
    plan = ExecutionPlan.compile(app.compile()["probe.increment"], registry)
    schema = StandardSchemaAdapter().compile(dict[str, list[int]])
    payload = {"items": [1, 2, 3]}
    container = DIContainer(registry)
    cases = ("schema", "success", "failure_then_success")
    records: dict[str, object] = {}

    def context(value: int) -> ExecutionContext:
        return ExecutionContext(Invocation(plan.definition.id, {"value": value}, {}), container)

    try:
        for case in cases:
            samples: list[int] = []
            cpu_start = wall_start = 0
            for index in range(-warmup, count):
                if index == 0:
                    cpu_start = process_time_ns()
                    wall_start = perf_counter_ns()
                start = perf_counter_ns()
                if case == "schema":
                    result = schema.validate(payload)
                    elapsed = perf_counter_ns() - start
                    if result != payload:
                        raise RuntimeError("unexpected validation result")
                else:
                    if case == "failure_then_success":
                        failed = await invoke_result(plan, context(-1))
                        if (
                            not isinstance(failed, Failure)
                            or failed.code != FailureCode.INTERNAL_FAILURE
                        ):
                            raise RuntimeError("unexpected failure classification")
                    outcome = await invoke_result(plan, context(41))
                    elapsed = perf_counter_ns() - start
                    if not isinstance(outcome, Success) or outcome.value != 42:
                        raise RuntimeError("unexpected invocation result")
                if index >= 0:
                    samples.append(elapsed)
            wall = perf_counter_ns() - wall_start
            cpu = process_time_ns() - cpu_start
            records[case] = {
                "samples_ns": samples,
                "nearest_rank_ns": percentiles(samples),
                "wall_ns": wall,
                "cpu_ns": cpu,
                "observations_per_second": count * 1e9 / wall,
            }
    finally:
        await container.aclose()
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rounds", type=int, default=12)
    parser.add_argument("--count", type=int, default=10000)
    parser.add_argument("--warmup", type=int, default=500)
    args = parser.parse_args()
    if min(args.count, args.rounds) < 1 or args.warmup < 0:
        parser.error("count and rounds must be positive and warmup non-negative")
    # Exercise failure logging without writing a line per iteration to stderr.
    logging.basicConfig(handlers=[logging.NullHandler()])
    print(
        json.dumps(
            {
                "schema_version": 1,
                "parameters": vars(args),
                "platform": platform.platform(),
                "python": sys.version,
                "gil_enabled": sys._is_gil_enabled(),
                "gc_enabled": gc.isenabled(),
                "versions": {name: version(name) for name in ("agnara", "agnara-cli")},
                "fresh_ns": fresh_processes(args.rounds),
                "warm": asyncio.run(warm_calls(args.count, args.warmup)),
            }
        )
    )


if __name__ == "__main__":
    main()
