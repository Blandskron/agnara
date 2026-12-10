# P315-03 free-threading ownership audit

Issue [#841](https://github.com/Blandskron/agnara/issues/841) audits the
[Python 3.15 readiness plan](python-315-readiness.md) at source commit
[`b774752`](https://github.com/Blandskron/agnara/tree/b774752d587e02f6e03473ed5d138b78792ef24f).
The audit records confinement, synchronization and test coverage for state
owned by Agnara. Platform and third-party compatibility belong to P315-02
and P315-11.

## State ownership

| Surface and source | Ownership, mutation and publication | Failure, shutdown and disposition |
| --- | --- | --- |
| [Application composition](../../packages/agnara/src/agnara/application.py) and [capability registry](../../packages/agnara/src/agnara/capability/registry.py) | The composition root owns app mounting and capability declaration. The registry's thread lock serializes insert, duplicate detection and freeze. Freeze copies entries to a read-only mapping. The mounted app view reflects the underlying composition dictionary. | Finish mounting and declaration before sharing compiled state. The registry lock covers its own mutations. It does not serialize compound application mounting or reads of the open registry. Keep composition on its startup owner. |
| [Exposure registry](../../packages/agnara/src/agnara/exposure/registry.py) and [compiled plans](../../packages/agnara/src/agnara/execution/plan.py) | Compilation constructs the exposure indexes and plan mappings before publication. The maps freeze their top-level bindings. Values can reference user handlers, adapters, policies or schemas. | Reject invalid declarations during compilation. Owners of referenced application objects are responsible for their internal synchronization. Publish copies at mutable metadata boundaries where the contract requires one. |
| [DI registry](../../packages/agnara/src/agnara/core/di/registry.py) and [container](../../packages/agnara/src/agnara/core/di/resolver.py) | Provider bindings belong to startup. The owning event loop runs the container, its singleton cache and exit stack. An asyncio lock serializes singleton initialization and rechecks the cache. Each invocation owns its provider cache and exit stack. | Providers enter their cleanup stacks before publication. Drain invocations before closing the container on its loop. The [DI contract](../DEPENDENCIES.md) requires keeping registry bindings unchanged once execution begins. Running multiple event loops requires separate containers. |
| [Idempotency store](../../packages/agnara/src/agnara/execution/idempotency.py) | The process-local store owns records and serializes claim, lookup, completion, abandonment, expiry and capacity with a thread RLock. The clock is evaluated inside the transition. Reservation tokens distinguish successive leases. | A stale reservation cannot publish a result. Failure or cancellation abandons the current reservation through the runtime. The probe below exercises the store in isolation across threads. External stores own persistence, retries and synchronization. |
| [Execution context](../../packages/agnara/src/agnara/execution/context.py), [runtime](../../packages/agnara/src/agnara/execution/runtime.py) and [policies](../../packages/agnara/src/agnara/policy/base.py) | Each invocation owns its context and mutable state. Nested invocations create a child context. The runtime publishes its plan lookup as read-only and evaluates policies in the invocation. Application policy objects and handler-captured state remain application-owned. | Preserve the pre-effect policy boundary and let cancellation unwind invocation-owned resources. Reusing one mutable execution context across concurrent invocations falls outside the invocation ownership contract. |
| [Kernel telemetry](../../packages/agnara/src/agnara/execution/telemetry.py) and [OpenTelemetry tracing](../../packages/agnara-telemetry/src/agnara_telemetry/tracing.py) | Hooks execute in the invocation context. The tracing adapter locks the invocation-to-span map. The context token is attached on start and detached by the paired terminal callback in that execution context. | Terminal processing removes the tracked entry before ending the span, and duplicate registration cleans up the redundant span. Shared tracer, meter, processor and exporter concurrency depend on the supplied SDK or host. |
| [HTTP composition](../../packages/agnara-http/src/agnara_http/composition.py) and [route registry](../../packages/agnara-http/src/agnara_http/_routing.py) | The composition root owns declarations, including WebSocket declarations. The route registry locks registration and freeze and publishes a read-only route trie. The compiled surface and singleton dependencies belong to one worker loop. Each request owns its transport and invocation state. | Honor ASGI lifespan on the worker loop. Finish request work before closing its resources. Concurrent registration tests exercise the registry within its own boundary. |
| HTTP documentation and discovery | Compiled dispatchers own copied problem-type maps and per-request projections. The [Swagger asset loader](../../packages/agnara-http/src/agnara_http/_swagger.py), [Scalar loader](../../packages/agnara-http/src/agnara_http/_scalar.py) and [ReDoc loader](../../packages/agnara-http/src/agnara_http/_redoc.py) cache verified local assets as read-only mappings. | A concurrent cache miss can repeat the load. Each result is independently verified. Discovery visibility callbacks remain host-owned and run before projection. |
| [MCP tool registry](../../packages/agnara-mcp/src/agnara_mcp/tools.py), [dispatcher](../../packages/agnara-mcp/src/agnara_mcp/dispatch.py) and [authorization](../../packages/agnara-mcp/src/agnara_mcp/authorization.py) | Registration and first snapshot publication share the tool registry lock. Dispatch routes and scope mappings are copied and read-only. A call uses the authenticated request context supplied by the host. The dispatcher shares the host container on its owning loop. | Close MCP clients and sessions before their container. Token verification, transport sessions and their state belong to the host or SDK. |
| [A2A exposure](../../packages/agnara-a2a/src/agnara_a2a/exposure.py) and [server](../../packages/agnara-a2a/src/agnara_a2a/server.py) | A lock guards the single skill slot and freeze. The compiled skill refers to its declared handler. Request execution and SDK task state belong to their runtime and host. | Compose the skill before serving. Coordinate server shutdown and container cleanup on the owning loop. SDK concurrency needs its own execution evidence. |
| [Events consumer](../../packages/agnara-events/src/agnara_events/_consumer.py) | One consumer owns the receive/stop race and one in-flight delivery. The host owns the delivery source and broker handles. Its stop event and consumer tasks run on the same loop. | Stop receiving, join owned tasks and settle according to the observed outcome. Uncertain settlement terminates consumption. Broker-driver and reconnect behavior remain host-owned. |
| CLI generation | Scaffolding plans and intermediate file state belong to one invocation. The generated example repository's records belong to the example application instance. | Concurrent processes targeting the same project directory need external coordination. Treat generated example state as application-owned. |

## Execution evidence

The 2026-12-10 runs used Windows 11 x64, official CPython 3.15.3t
(`v3.15.3:3c3c05e`, MSC 1952), uv 0.12.8 and pytest 9.1.1. They asserted that
`sys._is_gil_enabled()` was false before and after the workload.

| Check | Result and coverage |
| --- | --- |
| Core and HTTP ownership | 302 passed with `-X gil=0`, including barrier-controlled concurrent registry registration, idempotency lock-wait and expiry, DI singleton acquisition and cleanup, and policy/telemetry invocation behavior. |
| Events and OpenTelemetry | 96 passed in an isolated environment with OpenTelemetry API and SDK 1.45.2. The checks covered Events envelope and consumer shutdown/settlement plus trace and metrics hooks. The interpreter used its default GIL setting, checked before and after tests. |
| MCP on Windows | Blocked before test collection. `mcp==2.2.0` requires `pywin32>=311` on Windows. The available `pywin32==312` wheels had a conventional `cp315` build, with no `cp315t` build. Track the dependency cell in [#839](https://github.com/Blandskron/agnara/issues/839). |
| A2A on Windows | Blocked before test collection. With `a2a-sdk==1.3.0` and `pydantic==2.13.5`, uv attempted a source build of `pydantic-core==2.46.5`. The local MSVC linker was unavailable. A runner with the linker can distinguish a toolchain issue from an interpreter compatibility issue. |
| In-memory store stress | 250 rounds passed with eight workers, one event loop per worker operation and the GIL disabled. |

For the core run, install the checkout's `agnara` and `agnara-http`
distributions in the isolated 3.15t environment and run pytest for these
targets:

```text
tests/unit/test_capability_registry.py
tests/unit/execution/test_idempotency.py
tests/http/test_route_registry.py
tests/unit/di
tests/unit/policy
tests/unit/execution/test_policy_runtime.py
tests/unit/execution/test_telemetry.py
tests/unit/execution/test_telemetry_configuration.py
```

For Events and OpenTelemetry, install the checkout's `agnara`,
`agnara-events` and `agnara-telemetry` distributions and the pinned SDK.
Use `tests/events/test_consumer_settlement_and_lifecycle.py`,
`tests/events/test_exposure_and_envelope.py`, `tests/telemetry/test_tracing.py`
and `tests/telemetry/test_metrics.py`.

### Bounded store stress

Run this program with the checkout's `agnara` installed in a 3.15t
environment. Each worker drives its own event loop. Two barriers start
independent waves of claims and completion attempts. Each round requires
one claim, seven in-progress responses, one accepted completion and
consistent replay. The deadline bounds waiting on each wave.

```python
import asyncio
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from agnara import CapabilityId
from agnara.execution import (
    IdempotencyClaimed,
    IdempotencyCompleted,
    IdempotencyInProgress,
    IdempotencyScope,
    InMemoryIdempotencyStore,
)

WORKERS = 8
ROUNDS = 250
PAYLOAD = b'{"ok":true}'


def run_wave(pool, operation):
    barrier = Barrier(WORKERS, timeout=5)

    def worker():
        assert not sys._is_gil_enabled()
        barrier.wait()
        return asyncio.run(operation())

    futures = [pool.submit(worker) for _ in range(WORKERS)]
    return [future.result(timeout=10) for future in futures]


assert not sys._is_gil_enabled()
with ThreadPoolExecutor(max_workers=WORKERS) as pool:
    for attempt in range(ROUNDS):
        store = InMemoryIdempotencyStore(max_entries=1)
        scope = IdempotencyScope(
            CapabilityId.parse("audit.capture"),
            "audit-user",
            f"attempt-{attempt}",
            b"request",
        )
        claims = run_wave(pool, lambda: store.claim(scope, lease_ttl=30))
        reservations = [
            claim.reservation for claim in claims if isinstance(claim, IdempotencyClaimed)
        ]
        assert len(reservations) == 1
        assert sum(isinstance(claim, IdempotencyInProgress) for claim in claims) == 7

        completion = run_wave(
            pool, lambda: store.complete(reservations[0], PAYLOAD, result_ttl=60)
        )
        assert completion.count(True) == 1
        replay = asyncio.run(store.lookup(scope))
        assert isinstance(replay, IdempotencyCompleted)
        assert replay.result == PAYLOAD
assert not sys._is_gil_enabled()
print(f"{ROUNDS} rounds passed with {WORKERS} threads and the GIL disabled")
```

## Disposition

The audited code uses lock-protected transitions, publication of read-only
indexes, and explicit event-loop or invocation ownership. Preserve those
boundaries when adding host integrations. Full free-threaded compatibility
requires P315-02 platform and SDK runs, plus P315-11 evidence for dependency
imports and their GIL behavior.
