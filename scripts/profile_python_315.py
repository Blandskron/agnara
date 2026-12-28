"""Sample one benchmark path with Tachyon, separately from timing runs.

Run from the repository root with python -m scripts.profile_python_315.
Adapter workloads require the corresponding package and its dependencies.
"""

import argparse
import asyncio
import gc
import json
import sys
import sysconfig
import time
from collections.abc import AsyncIterator
from contextlib import AsyncExitStack, asynccontextmanager
from statistics import median

from agnara import CapabilityDefinition, CapabilityId
from agnara.di import DIContainer, DIRegistry
from agnara.execution import ExecutionPlan, InvocationStartEvent, InvocationTerminalEvent, Success
from benchmarks import runtime_paths as paths

WORKLOADS = (
    "stream_open",
    "compiled_invoke",
    "di_ten",
    "policy_three",
    "idempotency_miss",
    "nested_depth_three",
    "http",
    "binding",
    "telemetry",
    "mcp",
    "stack_enter",
    "stack_callback",
)


@asynccontextmanager
async def _noop() -> AsyncIterator[None]:
    yield


async def _stack(name: str, count: int) -> int:
    stacks = [AsyncExitStack() for _ in range(count)]
    managers = [_noop() for _ in stacks]
    try:
        start = time.perf_counter_ns()
        if name == "stack_enter":
            for stack, manager in zip(stacks, managers, strict=True):
                await stack.enter_async_context(manager)
        else:
            for stack, manager in zip(stacks, managers, strict=True):
                stack.push_async_callback(manager.gen.aclose)
        return time.perf_counter_ns() - start
    finally:
        for stack in reversed(stacks):
            await stack.aclose()


def _project(name: str, count: int) -> int:
    outcome: Success[object] = Success({"value": 42})
    if name == "http":
        from agnara_http._response import _serialize_success

        start = time.perf_counter_ns()
        for _ in range(count):
            response = _serialize_success(outcome)
        elapsed = time.perf_counter_ns() - start
        assert response.status == 200 and response.body == b'{"value":42}'
    else:
        from agnara_mcp import project_mcp_result

        start = time.perf_counter_ns()
        for _ in range(count):
            result = project_mcp_result(outcome)
        elapsed = time.perf_counter_ns() - start
        assert getattr(result, "structured_content", None) == {"result": outcome.value}
    return elapsed


class _Observer:
    def on_invocation_start(self, event: InvocationStartEvent) -> None: ...
    def on_invocation_terminal(self, event: InvocationTerminalEvent) -> None: ...


async def _binding(count: int) -> int:
    from agnara_http._binding import _bind_request, _BindingSource, _HTTPBindingPlan, _InputBinding

    plan, container = paths._dependency_plan(0)
    try:
        binding = _HTTPBindingPlan.compile(plan, (), [_InputBinding("value", _BindingSource.QUERY)])

        async def receive() -> dict[str, object]:
            raise AssertionError("query-only request read a body")

        start = time.perf_counter_ns()
        for _ in range(count):
            payload = await _bind_request(
                binding, path_parameters={}, query_string=b"value=41", headers=[], receive=receive
            )
        elapsed = time.perf_counter_ns() - start
        assert payload == {"value": 41}, payload
        return elapsed
    finally:
        await container.aclose()


async def measure(name: str, count: int) -> int:
    """Return elapsed ns for the selected batch, excluding setup and teardown."""
    if count < 1 or name not in WORKLOADS:
        raise ValueError("expected a known workload and a positive iteration count")
    if name.startswith("stack_"):
        return await _stack(name, count)
    if name in {"http", "mcp"}:
        return _project(name, count)
    if name == "binding":
        return await _binding(count)
    if name == "stream_open":
        plan, container = paths._stream_plan()
        try:
            scenario = paths._stream_stage_scenarios(plan, container)[0]
            assert scenario.prepare_batch and scenario.cleanup_batch
            try:
                await scenario.prepare_batch(count)
                start = time.perf_counter_ns()
                opened = await scenario.run_batch(count)
                elapsed = time.perf_counter_ns() - start
                assert opened == count
                return elapsed
            finally:
                await scenario.cleanup_batch()
        finally:
            await container.aclose()
    if name == "nested_depth_three":
        runtime, container, entry = paths._nested_runtime(3)
        try:
            start = time.perf_counter_ns()
            nested = await paths._nested_batch(runtime, container, entry, count)
            elapsed = time.perf_counter_ns() - start
            assert nested == Success(42)
            return elapsed
        finally:
            await container.aclose()
    batch = paths._invoke_batch
    if name == "telemetry":
        registry = DIRegistry()
        definition = CapabilityDefinition(CapabilityId("profile", "hooks"), paths._handler)
        plan = ExecutionPlan.compile(definition, registry, hooks=[_Observer()])
        container = DIContainer(registry)
    elif name == "policy_three":
        plan, container = paths._policy_plan(3)
    elif name == "idempotency_miss":
        plan, container = paths._idempotent_plan()
        batch = paths._idempotency_miss_batch
    else:
        plan, container = paths._dependency_plan(10 if name == "di_ten" else 0)
    try:
        start = time.perf_counter_ns()
        value = await batch(plan, container, count)
        elapsed = time.perf_counter_ns() - start
        assert value == 42
        return elapsed
    finally:
        await container.aclose()


async def collect(name: str, count: int, samples: int) -> list[float]:
    """Warm the selected path, then measure independent batches on one loop."""
    await measure(name, min(count, 500))
    values = []
    for _ in range(samples):
        gc.collect()
        enabled = gc.isenabled()
        gc.disable()
        try:
            values.append(await measure(name, count) / count)
        finally:
            if enabled:
                gc.enable()
    return values


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workload", choices=WORKLOADS, default="stream_open")
    parser.add_argument("--iterations", type=int, default=2000)
    parser.add_argument("--samples", type=int, default=7)
    args = parser.parse_args()
    if min(args.iterations, args.samples) < 1:
        parser.error("iterations and samples must be positive")
    if sysconfig.get_config_var("Py_GIL_DISABLED") or not sys._is_gil_enabled():
        parser.error("use conventional Python with the GIL enabled")
    values = asyncio.run(collect(args.workload, args.iterations, args.samples))
    print(
        json.dumps(
            {
                "python": sys.version,
                "workload": args.workload,
                "iterations": args.iterations,
                "ns_per_op": values,
                "median_ns": median(values),
            }
        )
    )


if __name__ == "__main__":
    main()
