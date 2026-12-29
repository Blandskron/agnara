# Performance evidence and limits

**29 December 2026 • [develop f002a77](https://github.com/Blandskron/agnara/tree/f002a774f37e230e2d7df02056b5479755322006) • shared Windows host.**
The local run of the CI budget checker exposed a repeatability problem on this workstation.
The first register-and-freeze scaling ratio was 4.853 against 1.600. The seven
1,000-definition batches ranged from 679.5 to 3,650 ns per definition,
a 5.4× spread within that size alone. [Repeat results](#regression-control)
matter more than a single number. Do not change the registry, loosen a budget
or publish a ranking from this run.

## Reproduction

- Windows 11 AMD64 build 26300, Core i7-1165G7, 8 logical CPUs, 31.7 GiB
  physical RAM, unpinned power and concurrent load. CPython 3.14.4
  (`23116f9`, GIL on), QueryPerformanceCounter with reported 100 ns
  resolution. The version is deliberate for comparison with budget calibration.
  This is a checkout with editable distributions reporting 1.0.4.
- [Lockfile](../../../uv.lock) at the source commit. FastAPI 0.141.1,
  Starlette 1.6.0, Litestar 2.24.0, Pydantic 2.13.5, MCP 2.2.0,
  OpenTelemetry SDK 1.45.2. No external service, model, socket or server.
- [Measurements](measurements.json) retain the elapsed batches, memory
  observations, gate results, lock digest, raw fresh-process observations
  and the additional probe’s sample counts, ranges and percentiles. The
  compact record drops local paths and redundant statistics. Rerun the
  commands for native JSON and per-call observations.
- Run from the repository root. Use the dated source plus the
  [standalone probe](../../../scripts/research/runtime_probe.py) from this review.
  Store output under an ignored directory. The first commands use the
  locked environment's Python. Keep each measured process separate.
  Repeat the first measurement and checker twice with distinct output
  filenames. Record every exit status.

```sh
uv sync --locked --python 3.14.4
uv run --no-sync python benchmarks/runtime_paths.py --output .venv/runtime-paths.json
uv run --no-sync python scripts/check_performance_budgets.py --record .venv/runtime-paths.json
uv run --no-sync python benchmarks/runtime_invocation.py --json
uv run --no-sync python benchmarks/http_frameworks.py --json
uv run --no-sync python benchmarks/mcp_tool_invocation.py --json
uv run --no-sync python benchmarks/telemetry_overhead.py --json
uv run --no-sync python benchmarks/frozen_value_type_memory.py
uv run --no-sync python benchmarks/free_threading_concurrency.py --json
uv run --no-sync python scripts/research/runtime_probe.py
uv run --no-sync pytest tests/benchmarks tests/unit/test_free_threading_benchmark.py tests/unit/test_python_315_benchmarks.py tests/docs/test_agent_discovery.py tests/research/test_runtime_probe.py
```

For the separate 3.15.3t observation, install only the wheel built from this
checkout into a fresh environment. These commands use the local Windows
layout. Change `Scripts/python.exe` to `bin/python` on POSIX.

```sh
uv build --package agnara --wheel --out-dir .artifacts/strat/wheel
uv venv --no-project --python 3.15.3t .artifacts/strat/venv315t
uv pip install --python .artifacts/strat/venv315t/Scripts/python.exe --no-deps --no-index .artifacts/strat/wheel/agnara-1.0.4-py3-none-any.whl
.artifacts/strat/venv315t/Scripts/python.exe -X gil=0 benchmarks/free_threading_concurrency.py --require-gil-disabled --json
```

## What the scripts exercised

Medians below summarize **batch means**. The last column defines the
measurement boundary. No percentile or end-to-end latency follows from them.
All invocation numbers are microseconds per operation, rounded to two decimals.
The schedule gives measured batches × iterations after the warmup batches.
For each scenario divide each `elapsed_ns` value by the iteration count
and by `operations_per_iteration` where present. For threads use the
reported `total_operations_per_sample` as divisor instead.

| Script in [benchmarks](https://github.com/Blandskron/agnara/tree/f002a774f37e230e2d7df02056b5479755322006/benchmarks) | Schedule | Local observation |
| --- | --- | --- |
| `runtime_paths.py` first run | 7 × 2,000 after 2 | Fresh context 77.35, DI one/ten 101.35/197.25, allow policies one/three 80.64/64.93. The reversal illustrates temporal variation. Opening/pull/completion 18.40/5.52/2.81 use separate prepared states. The complete 16-unit stream cost 6.82 per unit. |
| Same, startup | 7 batches per size, separate traced allocation pass | Compile per definition at 100/1,000 was 164.79/248.65. Peak traced bytes per definition were 2,694.74/1,872.75. Definitions already existed. |
| `runtime_invocation.py` | 7 × 10,000 after 2 | Reused context, compiled 21.50 and canonical 37.32. No comparison to fresh contexts across processes. |
| `http_frameworks.py` | 9 × 2,000 after 2 | In-process Agnara GET 237.58. Five paths return the same JSON. Routing, validation and serialization differ. A private ASGI fixture omits server and application startup. |
| `mcp_tool_invocation.py` | 9 × 1,000 after 2 | Async Agnara handler 177.11, in-process client 1,566.08. Only the MCPServer fixture declares an output schema in this comparison, adding client validation. |
| `telemetry_overhead.py` | 9 × 20,000 after 3 | No hooks 33.78, metrics 124.12, tracing 253.10, both 342.23. Ordered runs use an in-memory exporter which retains spans. |
| `frozen_value_type_memory.py` | 5 × 10,000 instances | Median retained bytes were 965,672 for slotted and 1,365,672 for dictionary-backed values. The list is included. No RSS inference. |
| `free_threading_concurrency.py` | 5 batches after 1 at 1/2/4 threads, 400 base iterations scaled per fixture | Compiled calls per second on 3.14.4 were 14,669 / 15,244 / 15,388. The separate 3.15.3t run verified GIL off in every worker across 15 cells and at shutdown. Its single-thread and four-thread rates varied by over 14× on this loaded host. Discard any inference about scaling or interpreter speed. |

Focused checks passed 66 tests with one skip for unavailable symlink
creation, plus two probe tests. The [discovery protocol](../../AGENT_DISCOVERY_BENCHMARK.md) is a separate
human/model evaluation. Prompt and rubric contract checks do not run a model.
The [historical profiles and paired interpreter comparisons](../../../PERFORMANCE.md#runtime-benchmark-matrix)
remain tied to their own commits. This audit replays the seven scripts with
defaults. It does not repeat all historical OS pairs or experimental patches.

## Individual calls and process startup

The additional probe rotates three isolated child process commands for
12 rounds. The OS file cache can be warm. Parent wall medians in milliseconds
were 212.94 for an empty command, 682.95 for core import and 1,044.53 for
CLI help. Child-only `import agnara` had median 435.72 ms.
Do not subtract the medians. The child clock excludes interpreter startup.
The CLI includes help generation and output capture. Neither starts a server.

One task executes 500 warmups followed by 10,000 observations per row, GC
enabled. Each invocation uses an explicit integer output contract, a fresh
context and one shared container closed in `finally`. The failure pair checks
the canonical classification before the next independent successful call.
The standalone command uses a null log handler. Durations include harness
branches and clock overhead. Percentiles use nearest ranks of individual
observations. Whole-loop CPU and throughput include checks and sample storage.

| Observation | P50 / P95 / P99 µs | Process CPU ms | Observations/s |
| --- | ---: | ---: | ---: |
| Standard schema, one mapping holding three integers | 1.8 / 4.5 / 11.8 | 46.9 | 272,264 |
| Canonical increment | 50.7 / 141.2 / 484.2 | 640.6 | 12,803 |
| Handler failure then successful increment | 175.1 / 413.6 / 650.8 | 2,046.9 | 4,660 |

The Windows CPU counter is coarse enough for the short schema series to
report more CPU than elapsed time. Use longer series for cost attribution.
A pair counts once. It measures local recovery after a handler exception.
It cannot establish recovery from a crash,
persistence, backoff, idempotent effects or sustained service throughput.

## Regression control

The required [CI job](../../../.github/workflows/ci.yml) tests synthetic
failure and success, records real measurements, enforces the
[15 reviewed limits](../../performance/budgets.json) and retains the artifact
even on failure. The aggregate CI job depends on it. No budget changed.
All three stored calibration records passed the checker again.

| Run on same checkout | Registration scaling | Compile scaling | Budget checker |
| --- | ---: | ---: | --- |
| First | 4.853 | 1.509 | Failed registration scaling |
| Second | 2.320 | 0.886 | Failed registration scaling |
| Third | 0.882 | 0.557 | Passed |

Each scaling ratio divides per-capability cost at 1,000 by cost at 100.
The first run used `--json` redirected as UTF-8, the repeats used
`--output`. Both serialize after measurement. Recheck in an idle, pinned
environment with interleaved sizes and alternating baseline/candidate order.
Keep the existing required job and every failed record. A later passing
observation cannot clear an earlier breach.

Two details qualify what a green gate proves.

1. The [checker](../../../scripts/check_performance_budgets.py) trusts supplied
   summaries. In an isolated copy of calibration 1, omitting `config` and
   `results` left all 15 checks green. CI itself generates the record.
   For reusable evidence, reject missing samples, unexpected sizes and
   incorrect sample counts, recompute medians and ratios, and test that the
   three real calibrations still pass. The budget rationale says at least
   1.6× headroom, yet 200 / 125.5 and 4,096 / 2,695 fall below that factor.
   Reconcile the description with the reviewed limits before recalibration.
2. The [paired workflow](../../../.github/workflows/python-315-benchmarks.yml)
   records both exit codes without enforcing them. A conventional 3.15 record
   cannot satisfy a profile restricted to 3.14. Both this and the
   [3.15t workflow](../../../.github/workflows/python-315t-benchmarks.yml)
   still watch retired research filenames. Point filters at current inputs,
   label unsupported profiles explicitly and pair each new threshold with an
   intentional failure fixture. A 3.15-specific budget needs separate
   calibration. Preserve existing release protections.

## Python decisions

The [CPython release index](https://www.python.org/downloads/) lists
3.14.11 and 3.15.3 as the current bugfix releases for these lines at the
audit date. Keep the published minimum and test against exact patches.

- [3.14](https://docs.python.org/3.14/whatsnew/3.14.html) defers annotations
  and exposes asyncio introspection and multiple interpreters. Resolve trusted
  annotations during compilation. Measure worker startup and data transfer
  separately before placing CPU-bound work in host-managed interpreters.
  [GC behavior changed in 3.14.5](https://docs.python.org/3.14/library/gc.html),
  so the 3.14.4 GC-enabled probe needs its own baseline.
- [3.15](https://docs.python.org/3.15/whatsnew/3.15.html) adds explicit lazy
  imports, frozen dictionaries, sentinels, sampling tools and a free-threaded
  ABI. Retain the existing mapping and sentinel semantics until ordering,
  snapshot behavior, serialization and typing tests justify a migration.
  [The JIT experiment](../../../PERFORMANCE.md#cpython-315-jit-experiment)
  measured slower framework calls on one Windows build. Keep JIT optional.
  Profile [stream opening](../../../PERFORMANCE.md#stream-opening-and-tachyon-profiles)
  against matched non-instrumented controls before changing the runtime.
- On [free-threaded CPython](https://docs.python.org/3.15/howto/free-threading-python.html),
  deferred reclamation and allocator differences can change RSS. Record
  traced allocations, retained objects and RSS separately with GIL state
  before imports, in each worker and at shutdown. The [dependency evidence](../python-315-validation.md#dependencies)
  records Windows 3.15t gaps for pywin32 and cryptography. Rerun locked clean
  wheel installs and source-fallback diagnostics separately. A passing core
  wheel leaves the ecosystem experimental.
- Keep structured concurrency under host ownership. [Task groups and
  timeouts](https://docs.python.org/3.15/library/asyncio-task.html) rely on
  cancellation propagation. Measure the time to join children and release
  resources after a deadline and after disconnect, alongside first response.

## Application experiment to run before broader claims

This is a proposed protocol. No live network, sustained-load or recovery SLO
has been validated here.

1. Freeze payloads of 1 and 64 KiB with expected output and error fixtures.
   Require identical policy, DI scope, schemas, serialization, cache state,
   idempotency and lifecycle checks. Compare a direct business function,
   compiled invocation, in-process adapter and loopback server in distinct
   rows. Keep validation-only Pydantic and msgspec trials separate until
   strict types, error shape and output behavior agree. Include event
   settlement, A2A cancellation, MCP and HTTP stream paths where supported.
2. Pin CPU, RAM, OS, power governor, interpreter, GIL/JIT/GC state, lock,
   server, worker count, compression and TLS. Record client hardware.
   Randomize five paired runs, alternating order. Use a fixed fake upstream
   first, then label remote service, model and network spans separately.
3. Measure a 60 s warmup and 15 min steady state at 1, 8, 32 and 128 clients.
   Derive open-loop rates from a pilot at 50%, 80% and 110% of saturation.
   Record scheduled arrival through completion including queue time, late
   submissions, rejections and timeouts. Report request P50/P95/P99,
   successful operations/s, error denominators, CPU seconds per success,
   peak and post-drain RSS, event-loop lag and queue depth. For streams
   record first unit, inter-unit gaps, backpressure and terminal cleanup.
4. Interrupt a worker after one recorded effect and before acknowledgement,
   redeliver the same key and inspect the durable application's effect ledger.
   Verify no duplicate committed effect, no leaked task or denied side effect.
   Report time to drain backlog and return to baseline error rate. Durability
   belongs to the chosen host and store.
5. Preserve raw artifacts by commit with environment metadata and all failures.
   Publish paired deltas and uncertainty across independent runs. Keep new
   application budgets advisory until repeated runner-specific measurements
   establish noise and a reviewed regression fixture reliably fails.
