# P315-04 paired conventional CPython 3.14 vs 3.15 benchmarks

[#859](https://github.com/Blandskron/agnara/issues/859) implements the paired
conventional benchmark baseline defined in the
[Python 3.15 readiness plan](python-315-readiness.md#p315-04--conventional-benchmark-baseline).
It follows the [P315-01 compatibility report](python-315-compatibility.md)
([#840](https://github.com/Blandskron/agnara/issues/840)), the
[P315-11 dependency matrix](python-315-dependencies.md)
([#839](https://github.com/Blandskron/agnara/issues/839)) and the
[P315-02 free-threaded validation](python-315-free-threaded.md)
([#854](https://github.com/Blandskron/agnara/issues/854)).

Python `>=3.14` remains the required CI and release baseline. Existing budgets
in [`docs/performance/budgets.json`](../performance/budgets.json) were not
modified. These paired same-runner results are baseline evidence, not a
portable ranking or official Python 3.15 support declaration (`P315-12`).

## Methodology and verified run

[`scripts/run_python_315_benchmarks.py`](../../scripts/run_python_315_benchmarks.py)
executed all six existing benchmark scripts under **both** conventional
CPython `3.14.11` and `3.15.3` (`gil_enabled=True`, `Py_GIL_DISABLED=False`)
inside the **same single runner job** per OS, using isolated locked virtual
environments from `uv.lock`. Two rotated rounds (`AB`, then `BA`) canceled
order bias.

[Run 51504722694](https://github.com/Blandskron/agnara/actions/runs/51504722694)
tested PR #860 commit `4b440b23434c2ee35ebf47c62c40ef35388e7953` (test merge
`6195aa4a840762dd8f5b33e71d5ac2ac63063420`, merged into `develop` as
`16fc6b9`) on 2026-12-24:

| Runner | Builds (same host, `confounded=False`) | `sys._jit` (`avail`/`enabled`) | `budgets.json` check (`3.14.11` / `3.15.3`) | Raw evidence |
| --- | --- | --- | --- | --- |
| [Linux x86-64, 4 CPUs](https://github.com/Blandskron/agnara/actions/runs/51504722694/job/159171537948) | `3.14.11` & `3.15.3` (GCC 15.2.0, glibc 2.43) | `False`/`False` on both | `rc=0` (all 15 satisfied) / `rc=1` (profile mismatch) | [Linux artifact](https://github.com/Blandskron/agnara/actions/runs/51504722694/artifacts/17736115482) |
| [Windows Server 2025 x64, 4 CPUs](https://github.com/Blandskron/agnara/actions/runs/51504722694/job/159171538402) | `3.14.11` (MSC 1944) & `3.15.3` (MSC 1952) | `True`/`False` on both | `rc=0` (all 15 satisfied) / `rc=1` (profile mismatch) | [Windows artifact](https://github.com/Blandskron/agnara/actions/runs/51504722694/artifacts/17735316680) |
| [macOS 26.7.3 arm64, 3 CPUs](https://github.com/Blandskron/agnara/actions/runs/51504722694/job/159171538334) | `3.14.11` & `3.15.3` (Clang 21.0.0) | `True`/`False` on both | `rc=0` (all 15 satisfied) / `rc=1` (profile mismatch) | [macOS artifact](https://github.com/Blandskron/agnara/actions/runs/51504722694/artifacts/17733624467) |

All three runs reported **`confounded=False`** (`0` distribution version
differences across the locked environment). The `3.15.3` budget check returned
`rc=1` strictly because `budgets.json` pins `python_major_minor == "3.14"`.

> [!NOTE]
> Recording `sys._jit.is_available()` surfaced that the GitHub-provided
> `3.15.3` builds expose JIT support on **Windows x64** and **macOS arm64**
> (`False` by default) but not on **Linux x86-64**. This informs runner
> selection for `P315-06`.

## Paired results (`3.15.3` / `3.14.11` ratio)

Median across the two rotated rounds per runner. Lower latency and memory are
better (`<1.000x` means `3.15.3` is faster or smaller than `3.14.11`).

### Core runtime, startup and memory (`runtime_paths`, `runtime_invocation`, `frozen_value_type_memory`)

| Metric | Linux x86-64 | Windows x64 | macOS arm64 |
| --- | ---: | ---: | ---: |
| `runtime_invocation.direct_async_handler` | 74.6 → 74.4 ns (`0.997x`) | 92.7 → 75.9 ns (`0.819x`) | 73.3 → 73.0 ns (`0.996x`) |
| `runtime_invocation.compiled_invoke` | 5,454 → 5,265 ns (`0.965x`) | 7,659 → 6,454 ns (`0.843x`) | 3,821 → 4,196 ns (`1.098x`) |
| `runtime_invocation.canonical_invoke_result` | 7,035 → 6,962 ns (`0.990x`) | 10,047 → 8,604 ns (`0.856x`) | 5,464 → 5,087 ns (`0.931x`) |
| `runtime_paths.compiled_invoke` | 8,857 → 8,893 ns (`1.004x`) | 12,781 → 11,027 ns (`0.863x`) | 8,065 → 7,447 ns (`0.923x`) |
| `runtime_paths.dependency_injection_one` | 10,630 → 10,612 ns (`0.998x`) | 15,468 → 13,134 ns (`0.849x`) | 9,582 → 9,814 ns (`1.024x`) |
| `runtime_paths.dependency_injection_ten` | 17,578 → 17,327 ns (`0.986x`) | 25,879 → 21,276 ns (`0.822x`) | 16,836 → 14,591 ns (`0.867x`) |
| `runtime_paths.policy_evaluation_one` | 8,975 → 8,995 ns (`1.002x`) | 12,996 → 11,336 ns (`0.872x`) | 7,951 → 7,694 ns (`0.968x`) |
| `runtime_paths.policy_evaluation_three` | 9,425 → 9,453 ns (`1.003x`) | 13,501 → 11,828 ns (`0.876x`) | 8,228 → 7,581 ns (`0.921x`) |
| `runtime_paths.execution_identity` | 8,235 → 8,271 ns (`1.004x`) | 11,827 → 10,455 ns (`0.884x`) | 7,608 → 6,516 ns (`0.856x`) |
| `runtime_paths.idempotency_hit` | 14,258 → 14,196 ns (`0.996x`) | 20,785 → 17,289 ns (`0.832x`) | 12,337 → 11,875 ns (`0.963x`) |
| `runtime_paths.idempotency_miss` | 28,681 → 28,306 ns (`0.987x`) | 38,950 → 34,589 ns (`0.888x`) | 21,114 → 20,303 ns (`0.962x`) |
| `runtime_paths.nested_depth_one` | 23,295 → 22,606 ns (`0.970x`) | 33,089 → 27,855 ns (`0.842x`) | 18,544 → 17,800 ns (`0.960x`) |
| `runtime_paths.nested_depth_three` | 50,449 → 50,134 ns (`0.994x`) | 70,637 → 60,450 ns (`0.856x`) | 38,946 → 36,747 ns (`0.944x`) |
| `runtime_paths.embedded_runtime_invoke` | 10,472 → 10,250 ns (`0.979x`) | 15,024 → 13,159 ns (`0.876x`) | 8,487 → 8,764 ns (`1.033x`) |
| `runtime_paths.stream_open` | 4,277 → 6,758 ns (**`1.580x`**) | 6,559 → 8,997 ns (**`1.372x`**) | 3,230 → 5,067 ns (**`1.569x`**) |
| `runtime_paths.stream_per_item` | 964 → 975 ns (`1.011x`) | 1,416 → 1,196 ns (`0.845x`) | 773 → 831 ns (`1.075x`) |
| `runtime_paths.stream_completion` | 418 → 419 ns (`1.001x`) | 572 → 473 ns (`0.827x`) | 338 → 318 ns (`0.940x`) |
| `runtime_paths.streaming_unit` | 1,510 → 1,806 ns (`1.196x`) | 2,189 → 2,189 ns (`1.000x`) | 1,286 → 1,399 ns (`1.088x`) |
| `registration_ns_per_cap.100` | 367 → 340 ns (`0.927x`) | 561 → 392 ns (`0.698x`) | 306 → 289 ns (`0.944x`) |
| `registration_ns_per_cap.1000` | 359 → 328 ns (`0.915x`) | 552 → 374 ns (`0.677x`) | 326 → 305 ns (`0.933x`) |
| `compile_ns_per_cap.100` | 59,297 → 58,360 ns (`0.984x`) | 74,707 → 68,377 ns (`0.915x`) | 41,989 → 42,052 ns (`1.001x`) |
| `compile_ns_per_cap.1000` | 60,033 → 58,939 ns (`0.982x`) | 75,729 → 68,555 ns (`0.905x`) | 39,088 → 42,746 ns (`1.094x`) |
| `compile_peak_bytes_per_cap.100` | 2,683.4 → 2,605.5 B (`0.971x`) | 2,683.4 → 2,605.5 B (`0.971x`) | 2,683.4 → 2,605.5 B (`0.971x`) |
| `compile_peak_bytes_per_cap.1000` | 1,431.9 → 1,427.0 B (`0.997x`) | 1,432.0 → 1,427.0 B (`0.997x`) | 1,432.0 → 1,427.1 B (`0.997x`) |
| `frozen_value_type_memory` (slotted / dict) | 965,680 / 1,365,680 B (`1.000x`) | 965,672 / 1,365,672 B (`1.000x`) | 965,680 / 1,365,680 B (`1.000x`) |

### HTTP, MCP and telemetry adapters

| Metric | Linux x86-64 | Windows x64 | macOS arm64 |
| --- | ---: | ---: | ---: |
| `http_frameworks.direct_asgi` | 3,440 → 3,304 ns (`0.960x`) | 4,448 → 3,861 ns (`0.868x`) | 2,788 → 2,549 ns (`0.914x`) |
| `http_frameworks.starlette` | 10,279 → 9,487 ns (`0.923x`) | 13,905 → 11,416 ns (`0.821x`) | 8,317 → 7,298 ns (`0.877x`) |
| `http_frameworks.litestar` | 19,591 → 18,920 ns (`0.966x`) | 28,024 → 23,985 ns (`0.856x`) | 13,722 → 12,454 ns (`0.908x`) |
| `http_frameworks.fastapi` | 31,582 → 29,966 ns (`0.949x`) | 42,642 → 37,241 ns (`0.873x`) | 21,329 → 18,528 ns (`0.869x`) |
| `http_frameworks.agnara_http` | 38,350 → 38,002 ns (`0.991x`) | 50,231 → 45,672 ns (`0.909x`) | 23,783 → 21,795 ns (`0.916x`) |
| `mcp.handler.agnara_mcp_async` | 21,871 → 21,799 ns (`0.997x`) | 30,371 → 28,005 ns (`0.922x`) | 17,157 → 15,883 ns (`0.926x`) |
| `mcp.handler.mcpserver_async` | 18,999 → 19,324 ns (`1.017x`) | 25,769 → 24,587 ns (`0.954x`) | 14,747 → 14,327 ns (`0.971x`) |
| `mcp.client.agnara_mcp_async` | 155,553 → 154,949 ns (`0.996x`) | 238,307 → 240,865 ns (`1.011x`) | 158,648 → 165,227 ns (`1.041x`) |
| `mcp.client.mcpserver_async` | 169,022 → 169,254 ns (`1.001x`) | 256,482 → 265,143 ns (`1.034x`) | 172,414 → 174,374 ns (`1.011x`) |
| `telemetry.no_hooks` | 5,192 → 5,214 ns (`1.004x`) | 7,807 → 6,513 ns (`0.834x`) | 3,973 → 3,810 ns (`0.959x`) |
| `telemetry.otel_metrics_and_tracing` | 60,865 → 59,791 ns (`0.982x`) | 83,679 → 70,640 ns (`0.844x`) | 40,511 → 45,885 ns (`1.133x`) |

## Key observations and follow-up leads

1. **Consistent `stream_open` slowdown on 3.15.3 across all three OSes**:
   `stream_open` regressed **`+58.0%` on Linux**, **`+37.2%` on Windows** and
   **`+56.9%` on macOS** (`streaming_unit` shifted `+19.6%` Linux, `+8.8%`
   macOS, `0.0%` Windows). `stream_per_item` and `stream_completion` did not
   regress similarly. Target `stream_open` explicitly during **P315-07**
   profiling (`profiling.sampling` / Tachyon).
2. **Modest gains and lower compile peak memory elsewhere**:
   `compile_peak_bytes_per_cap.100` dropped identically from `2,683.4` to
   `2,605.5` bytes (`-2.9%`) on all three OSes. Capability registration was
   faster on all three OSes (`-32.3%` Windows, `-8.5%` Linux, `-6.7%` macOS at
   1,000 capabilities). `frozen_value_type_memory` remained identical down to
   the byte on every OS.
3. **Missing workload coverage recorded as future work** (not silently
   substituted):
   - dedicated standalone schema-validation microbenchmark (Pydantic, msgspec
     and stdlib dataclasses outside HTTP request handling);
   - cold-start subprocess import timing for `agnara` and `agnara-cli`;
   - in-process HTTP SSE / WebSocket streaming benchmark.
