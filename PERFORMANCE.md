# Performance and benchmarks

[Coverage](#coverage) · [Budgets](#performance-budgets) · [Runtime paths](#runtime-paths) · [Invocation](#runtime-invocation) · [HTTP](#http-frameworks) · [MCP](#mcp-tool-invocation) · [Telemetry](#telemetry-overhead) · [Python comparison matrix](#runtime-benchmark-matrix) · [Version comparison](#python-315-results) | [Free threading](#free-threaded-core-results) | [Tachyon](#stream-opening-and-tachyon-profiles)

For agent task scoring, see the [discovery rubric](docs/AGENT_DISCOVERY_BENCHMARK.md).

## Optimization order

1. eliminate unnecessary work;
2. move reflection to startup;
3. freeze immutable structures;
4. avoid allocations on hot paths;
5. cache compiled binders/serializers safely;
6. benchmark;
7. optimize Python;
8. consider native acceleration only with evidence.

## Rust policy

Rust is allowed only after an ADR that includes:

- measured bottleneck;
- expected gain;
- FFI cost;
- wheel strategy;
- Python 3.14t implications;
- fallback behavior;
- maintenance cost.

## Coverage

This inventory separates release-gate evidence from comparative and exploratory
measurements.  A benchmark is not a release budget merely because it emits a
number.

| Benchmark | Engineering question | Timed boundary | Gate status |
| --- | --- | --- | --- |
| `runtime_paths.py` | Did final compiled core paths regress? | Registration/freeze and plan compilation at startup; warm core invocation and selected feature paths. | `docs/performance/budgets.json` gates calibrated complete-invocation, embedding, registration/freeze, scaling and memory metrics. Independent stream-opening, per-item and completion observations remain evidence, not limits. |
| `runtime_invocation.py` | What does the bare warm compiled invocation cost? | One direct handler, `invoke`, and `invoke_result` over a precompiled plan. | Context only; its direct-handler ratio is duplicated as a coarse guard in `runtime_paths.py`. |
| `telemetry_overhead.py` | Does no-op telemetry remain guarded? | Precompiled invocation with and without registered hook work. | Context only; ADR 0058 owns the semantic guard. |
| `http_frameworks.py` | How do identical in-process ASGI exchanges compare? | One warm ASGI request, compiled routing, binding, invocation and JSON response; no server or network. | Comparison research only. Never a release gate or framework claim. |
| `mcp_tool_invocation.py` | How do equivalent MCP tool calls compare? | SDK server dispatch and canonical projection, with scenario rotation. | Comparison research only. Never a release gate or protocol conformance claim. |
| `free_threading_concurrency.py` | How does concurrency scale with the GIL disabled? | Paired 3.15 and 3.15t runs with verified GIL state. | Research only. |
| `frozen_value_type_memory.py` | What memory is retained by frozen value representations? | Object allocation/retention experiment. | Exploratory only. |

### Final-semantics coverage

`runtime_paths.py` records each timed operation's scope and validates its
result after every sample.  The scenarios cover cold/startup registration and
compile scaling, warm async invocation, one and ten DI dependencies, one and
three policies, execution identity, idempotency claim and reuse, depth-one and
depth-three same-snapshot composition, and the ADR 0094 host-to-runtime
embedding call.  It also separates stream opening, one consumer pull, normal
completion, and a complete 16-unit lifecycle.

The fixed fixtures intentionally avoid a combinatorial matrix: one scalar
payload, one async handler, one process/task and standard-library JSON only
where idempotency stores a result.  The JSON record declares those dimensions,
the absence of an ASGI server, timer properties, CPU/OS, Python build and GIL
state.  HTTP routing/serialization and MCP dispatch use their own explicit
in-process comparison boundaries; their outputs must not be used as competitor
or server-throughput gates.

The current schema-2 calibration records support reviewed embedding and
registration/freeze limits. CI runs a deterministic artificial fail/pass proof
before the machine-dependent record. Independent stream-phase observations
remain ungated measurements.

## Performance budgets

[docs/performance/budgets.json](docs/performance/budgets.json) is the single source of truth for Agnara's
enforced performance limits. `scripts/check_performance_budgets.py` reads it and
fails when a measured value exceeds its limit. CI runs that gate in the
`Performance budgets` job.

The file is schema version 2. The checker refuses another version, unknown
budget metric names, an unsupported record schema, duplicate or unbudgeted
benchmark records, and any enforceable recorded metric without a budget. It
also verifies the declared CPython/Python/GIL execution profile and every
semantic execution dimension before comparing values. A typo, incomplete
artifact, or result from a different benchmark contract therefore cannot
silently become an unenforced pass. Adding a metric requires an intentional
checker, test, calibration-record and reviewed-budget change.

### Why budgets are ratios

Every latency budget is a ratio between two scenarios measured in the same
process, in the same run, within milliseconds of each other.

An absolute nanosecond limit does not survive contact with a shared CI runner.
A loaded machine would fail the gate without any code changing, and the usual
response to that is to widen the limit until it stops complaining, which leaves
a number that no longer detects anything. A ratio moves only when Agnara's own
cost moves relative to the interpreter underneath it.

Feature overhead is budgeted against `compiled_invoke`, a plain compiled
invocation, rather than against a bare `await handler()`. The bare handler costs
about 100ns, close enough to loop and timer overhead that it moved by 2x between
calibration runs; dividing a ~10µs runtime path by it inherits that noise. The
ratio to the bare handler is still recorded, as context for what the framework
costs at all, with a deliberately coarse limit.

Three checked-in schema-2 calibration records establish the current limits.
They include declared environment and semantic dimensions for the embedding,
registration/freeze and invocation paths. Absolute nanoseconds vary more
across machines, so the ratios and reviewed headroom are the enforced signal.

### What is budgeted

| Metric | Protects |
| --- | --- |
| `median_ratio_to_compiled_invoke` | What dependency injection, policy evaluation, execution identity, idempotency, nested invocation and streaming each cost over a plain invocation. |
| `median_ratio_to_reference` | What a compiled invocation costs over a bare awaited handler. Coarse. |
| `startup_scaling_ratio` | Compile cost per capability at 1,000 capabilities over the cost at 100. Catches compilation that stops being linear. |
| `startup_peak_bytes_per_capability` | Peak compile memory. Allocation counts are deterministic across runs, so this limit is tighter than the timing ones. |

The currently enforced streaming measure is per emitted unit over a complete
lifecycle. The benchmark also records opening, per-item pull and normal completion as
separate observations. Registration/freeze and the ADR 0094 embedding boundary
are likewise observed where no reviewed threshold exists. See
[benchmark coverage](#coverage).

### Running it

```bash
uv run python scripts/check_performance_budgets.py
```

That runs the benchmarks and checks them. To check a record you already have:

```bash
uv run python benchmarks/runtime_paths.py --json > runtime-paths.json
uv run python scripts/check_performance_budgets.py --record runtime-paths.json
```

The `Performance budgets` CI job first runs the deterministic synthetic
fail/pass proof in `tests/benchmarks/test_performance_budget_gate.py`. That
proof drives this same command-line checker with an over-budget artifact and
asserts a non-zero exit, then validates an in-budget artifact. The job then
records the real JSON artifact and runs the local command above against it.

### When the gate fails

A budget is a reviewed decision, not a number to adjust until CI is green.

The gate never rewrites `budgets.json`, and nothing else should either. If a
change makes a path genuinely and justifiably more expensive, edit the limit
deliberately in its own commit, move `observed_maximum` to the newly measured
value, and say in the `note` and the pull request why the cost is worth paying.
Widening a limit to clear a red run destroys the only evidence that the limit
was ever meaningful.

### Calibration

The preserved calibration is three runs of 7 samples x 2,000 iterations with
two warmup batches and the garbage collector disabled during sampling, on
CPython 3.14.4, Windows 11, x86-64, 8 CPUs, GIL enabled. Each existing limit
sits at 1.6x the highest recorded value. The raw records are in
`docs/benchmarks/data/`.

The three raw JSON records in `docs/benchmarks/data/` retain their full
execution profile and metric dimensions. Budgets were set from the maximum
observed value with reviewed headroom; no historical task identifier is needed
to interpret the current gate.

Every limit carries the `observed_maximum` it was calibrated against; a test
enforces that a budget without calibration evidence, or without headroom over
it, cannot be committed.

The limits are set to catch a regression of roughly 1.6x or worse on a feature
path. They are not a claim that Agnara is fast, a competitor ranking, or a
throughput figure.

### Known limitation

The limits were calibrated on one developer machine and are enforced on
GitHub-hosted runners, which are slower and noisier. The ratio design is what
makes that transfer defensible rather than exact. If the CI lane proves flaky in
practice, the correct response is to widen the specific limit with the runner
measurements recorded as evidence, not to delete the gate.

## Runtime paths

### Purpose

`PERFORMANCE.md#runtime-invocation` covers the bare compiled hot path. This benchmark covers
what the current performance gate protects: what a capability pays for
dependency injection, policy evaluation, execution identity, idempotency, nested
composition, framework-neutral embedding and streaming, plus distinct
registration/freeze and compile/startup scaling and memory.

It is the measurement behind `docs/performance/budgets.json`. It is not a claim
that one workstation's latency applies elsewhere, a competitor ranking, or a
throughput figure.

### Compared paths

Every complete-result scenario executes the same minimal async handler and
returns `42`.

| Scenario | What it adds over `compiled_invoke` |
| --- | --- |
| `direct_async_handler` | Nothing; a bare awaited handler, for context only. |
| `compiled_invoke` | The baseline every feature ratio is measured against. |
| `dependency_injection_one` | One invocation-scoped dependency. |
| `dependency_injection_ten` | Ten invocation-scoped dependencies. |
| `policy_evaluation_one` | One always-allow policy. |
| `policy_evaluation_three` | Three always-allow policies. |
| `execution_identity` | A principal and a per-invocation correlation id. |
| `idempotency_miss` | A fresh claim plus complete against the store. |
| `idempotency_hit` | Replay of one stored result. |
| `nested_depth_one` | One nested capability invocation through the runtime. |
| `nested_depth_three` | A three-level nested chain. |
| `embedded_runtime_invoke` | One ADR 0094 host-to-runtime `invoke_result` call through a frozen registry. |
| `stream_open` | The pre-output opening phase only; setup and close are outside the timer. |
| `stream_per_item` | One consumer pull from an already-open stream. |
| `stream_completion` | The normal terminal pull after a stream was drained. |
| `streaming_unit` | Per emitted unit of a 16-unit stream. |

The policies deliberately allow: a denying policy short-circuits and would
measure less work, not more. The dependencies are deliberately trivial to
construct, because the measurement is what the DI boundary costs, not what a
user's provider costs.

Unlike `runtime_invocation.py`, the execution context is constructed per
invocation rather than reused, because that is what a real caller does.

The three phase measurements are observations, not ratios: their preparation
and cleanup are intentionally outside the timer so each measures its real
operation rather than a full lifecycle. `streaming_unit` retains the complete
lifecycle divided by units and is the calibrated, comparable release metric.
The JSON record is schema version 2; version 1 consumers must not assume that
the added observations are comparable release ratios.

### Startup

Registration/freeze and plan compilation are each measured for 100 and 1,000
capabilities. Compile cost is reported as
nanoseconds and peak bytes per capability. The enforced signal is
`startup_scaling_ratio`, the per-capability cost at 1,000 divided by the cost at
100, which catches compilation that stops being linear in the number of
capabilities without asserting a wall-clock number.

Peak memory is captured with `tracemalloc` over a retained compile, so it
reflects what the compiled snapshot holds rather than transient garbage.

### Method

Each scenario is warmed independently, then sampled with the garbage collector
disabled during timed samples and restored afterwards. Correctness is checked
after every untimed warmup and every timed batch, so a scenario cannot get fast
by doing the wrong thing. Every elapsed sample is retained alongside the summary.

### Calibration record

The checked-in current calibration is three runs of 7 samples x 2,000 iterations
and 2 warmup batches on CPython 3.14.4, Windows 11, x86-64, 8 CPUs, GIL
enabled. It covers the final-semantics embedding and registration/freeze
measurements as well as the existing complete-path values. Nanoseconds per
operation, lower is better.

| Scenario | ns/op | x `compiled_invoke` | x bare handler |
| --- | ---: | ---: | ---: |
| `direct_async_handler` | 84 | — | — |
| `compiled_invoke` | 10,554 | — | 125.5 |
| `policy_evaluation_one` | 10,686 | 1.01 | 127.1 |
| `execution_identity` | 10,818 | 1.03 | 128.6 |
| `policy_evaluation_three` | 11,633 | 1.10 | 138.3 |
| `dependency_injection_one` | 16,926 | 1.60 | 201.3 |
| `dependency_injection_ten` | 24,244 | 2.30 | 288.3 |
| `idempotency_hit` | 20,208 | 1.91 | 240.3 |
| `idempotency_miss` | 38,028 | 3.60 | 452.2 |
| `nested_depth_one` | 45,534 | 4.31 | 541.4 |
| `nested_depth_three` | 98,446 | 9.33 | 1170.6 |
| `streaming_unit` (per unit) | 2,950 | 0.28 | 35.1 |

Startup: 2,695 peak bytes per capability at 100 capabilities and 2,357 at 1,000,
identical in every preserved run; scaling ratio 0.78-1.61 across three runs.

The raw records for all three preserved calibration runs are in `docs/benchmarks/data/`,
and `docs/performance/budgets.json` cites the maximum of each metric across
them as the value its limit was calibrated against.

### What the numbers say

Policy evaluation and execution identity are close to free. Ten dependencies
cost about 2.3x a plain invocation rather than ten times one dependency, so the
DI boundary has a fixed component rather than a purely per-dependency one.
Nested depth three costs about 2.2x nested depth one, which is close to linear
in depth.

### Regression that this benchmark found

`idempotency_miss` originally measured 174µs at 2,000 iterations against 37µs at
50, which is the signature of quadratic behaviour rather than noise.
`InMemoryIdempotencyStore._discard_expired` swept and copied every stored record
on every `claim`, `lookup`, `complete` and `abandon`. Measured directly, one
claim plus complete cost 18.9µs against an empty store and 473µs against 4,000
records, growing linearly per operation and therefore quadratically overall.

Expiry is now resolved for the record being touched, and the full sweep runs only
when capacity is actually exhausted. The same measurement is flat at about 9µs
from 0 to 4,000 records, and a single operation is about 2x cheaper even on an
empty store because `complete` no longer sweeps.

`tests/unit/execution/test_idempotency.py` pins this by counting full
traversals rather than by asserting a wall-clock number, so it cannot fail on a
loaded machine.

### Run

From the repository root, after `uv sync`:

```bash
uv run python benchmarks/runtime_paths.py
uv run python benchmarks/runtime_paths.py --json > runtime-paths.json
```

Enforce the budgets:

```bash
uv run python scripts/check_performance_budgets.py
```

## Runtime invocation

### Purpose

This benchmark measures the warm, transport-neutral execution kernel before
HTTP or another adapter adds decoding, routing, wire-format conversion,
serialization, or network cost. Core schema validation is included. It
supplies a reproducible baseline for E4.9; it is not a claim that one
workstation's latency applies to other Python builds or platforms.

### Compared paths

All scenarios execute the same minimal async handler and return the integer
`42`:

1. `direct_async_handler` awaits the handler directly.
2. `compiled_invoke` uses `agnara.execution.invoke`.
3. `canonical_invoke_result` uses `agnara.execution.invoke_result` and creates
   the protocol-neutral `Success` boundary.

The plan, invocation, execution context, and DI container are constructed once
before timing. The compiled scenarios still include capability identity and
protected-argument checks, telemetry event construction, policy iteration,
compiled strict input validation, the empty DI resolution scope, handler
dispatch, awaitable detection, and terminal event construction. They have no
policies, dependencies, telemetry hooks, or deadline.

Each scenario is warmed independently. The garbage collector is disabled only
during timed samples to reduce collection scheduling noise and is restored
afterward. Correctness is checked after every untimed warmup and timed batch.
The report retains every elapsed sample and summarizes nanoseconds per
operation with minimum, median, mean, maximum, and sample standard deviation.

### Run

From the repository root, after `uv sync`:

```bash
uv run python benchmarks/runtime_invocation.py
uv run python benchmarks/runtime_invocation.py \
  --iterations 100000 --samples 9 --warmups 3 --json
```

The JSON record includes the Git commit and dirty state, CPython version/build,
GIL mode when exposed by the interpreter, OS/platform, processor, CPU count,
timer details, sampling controls, raw samples, summaries, and median ratios to
the direct call.

### Recorded baseline

The initial baseline was recorded from a clean tree containing the committed
harness:

```text
recorded at: 2026-09-02T20:42:00.796115+00:00
commit: e25fa05639a86b5ca16358e6f47afe9c5f72a46d
dirty: false
command: .venv\Scripts\python.exe benchmarks\runtime_invocation.py --iterations 100000 --samples 9 --warmups 3 --json
platform: Windows 11 10.0.26200 (AMD64)
processor: Intel64 Family 6 Model 140 Stepping 1, GenuineIntel
logical CPU count: 8
Python: CPython 3.14.4 (tags/v3.14.4:23116f9, Apr 7 2026 14:10:54)
GIL enabled: true
timer: QueryPerformanceCounter(), 100 ns reported resolution
workload: one task, sequential warm invocations, integer payload {"value": 41}
server / workers / serializer / concurrency: not applicable to this in-process benchmark
```

| Scenario | Minimum ns/op | Median ns/op | Mean ns/op | Maximum ns/op | Sample stdev ns/op | Median/direct |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct async handler | 87.298 | 107.047 | 102.871 | 120.614 | 12.679 | 1.00x |
| Compiled `invoke` | 5,623.986 | 6,953.200 | 6,792.540 | 7,752.341 | 583.275 | 64.95x |
| Canonical `invoke_result` | 7,263.325 | 7,711.570 | 7,693.491 | 7,934.519 | 224.467 | 72.04x |

The median absolute overhead relative to the direct async call on this one run
was approximately 6.85 microseconds for `invoke` and 7.60 microseconds for
`invoke_result`. These values characterize the current reference implementation
on the recorded conventional-GIL Windows build. They are not a cross-platform
claim, competitor comparison, regression threshold, or proof that any specific
runtime component is the bottleneck. Profiling and repeated measurements on
representative deployment builds must precede optimization.

### Input-validation checkpoint

Issue #111 added one precompiled strict `int` schema check to the measured
compiled paths. Two consecutive dirty-tree checkpoint runs used the same
command, source state, machine, interpreter, and sampling controls as the
initial baseline. Recording both is intentional: the fixed-order scenarios
showed substantial workstation frequency/scheduling variance, so selecting
only the more favorable run would overstate precision.

```text
source base commit: 86443bdcfc3f362505ac97470220f85a0f13db84
dirty: true (Issue #111 implementation under measurement)
recorded at: 2026-09-02T21:23:00.252289+00:00 and 2026-09-02T21:23:41.060965+00:00
command: .venv\Scripts\python.exe benchmarks\runtime_invocation.py --iterations 100000 --samples 9 --warmups 3 --json
```

| Scenario | First median ns/op | Second median ns/op | Observed median range |
| --- | ---: | ---: | ---: |
| Direct async handler | 88.287 | 90.201 | 88.287–90.201 |
| Compiled `invoke` | 11,040.347 | 6,807.125 | 6,807.125–11,040.347 |
| Canonical `invoke_result` | 12,278.055 | 11,789.887 | 11,789.887–12,278.055 |

The `invoke` checkpoint range straddles the original 6,953.200 ns/op median,
while both canonical checkpoint medians exceed the original 7,711.570 ns/op
median. Because the scenarios run in fixed batches and the two immediate runs
disagree materially for `invoke`, this evidence confirms that validation is
present in the measured hot path but does not isolate its cost reliably. A
future optimization claim should first add interleaved or externally controlled
benchmarking and repeat measurements on representative deployment systems.

## HTTP frameworks

### Purpose

This benchmark measures a narrow warm in-process ASGI boundary for E6.10. It
compares one `GET /benchmark` exchange returning `{"value":42}` through:

1. a direct ASGI reference with manual route matching and JSON serialization;
2. Starlette 1.6.0 routing and `JSONResponse`;
3. a typed FastAPI 0.141.1 route and JSON response;
4. a typed Litestar 2.24.0 route and JSON response;
5. Agnara's compiled route, protocol-neutral capability invocation and JSON
   response.

The applications and Agnara execution plan are built before timing. Each
measured operation creates the same ASGI scope, request event and response
collector. Correctness is checked after every warmup and after the timer stops
for every timed batch. The garbage collector is disabled only around timed
samples and restored afterward.

This is not a production throughput benchmark. It excludes the ASGI server,
socket, HTTP parser, network, application construction, startup, concurrency
and deployment configuration. Starlette performs no typed input validation in
this empty-input scenario. FastAPI and Litestar retain their typed route
machinery; Agnara also crosses its capability runtime boundary. The result is
useful only with those semantic differences visible.

### Reproducibility

The competitor versions are exact development pins and do not enter any
distributable Agnara package. From the repository root:

```bash
uv sync
uv run python benchmarks/http_frameworks.py
uv run python benchmarks/http_frameworks.py \
  --iterations 5000 --samples 11 --warmups 3 --json
```

The JSON contract records raw elapsed samples, nanoseconds per request,
minimum, median, mean, maximum and sample standard deviation. It also records
the deterministic rotating order, framework versions, sampling controls,
measurement boundary, Git state, Python/GIL/platform/processor/clock metadata
and median ratios to the direct ASGI reference. The order rotates on every
sample so no framework permanently owns the first or last position.

### Recorded baseline

Two consecutive runs were retained instead of selecting the more favorable
one:

```text
recorded at: 2026-09-04T02:33:46.970015+00:00 and 2026-09-04T02:34:08.019941+00:00
source base commit: 4eb6090d162831becf194cbae619f76f2b070703
dirty: true (Issue #159 benchmark implementation under measurement)
command: .venv\Scripts\python.exe benchmarks\http_frameworks.py --iterations 5000 --samples 11 --warmups 3 --json
platform: Windows 11 10.0.26200 (AMD64)
processor: Intel64 Family 6 Model 140 Stepping 1, GenuineIntel
logical CPU count: 8
Python: CPython 3.14.4 (tags/v3.14.4:23116f9, Apr 7 2026 14:10:54)
GIL enabled: true
timer: QueryPerformanceCounter(), 100 ns reported resolution
server / workers / network / concurrency: excluded
```

| Scenario | First median ns/request | Second median ns/request | Observed median range | Ratio range to direct ASGI |
| --- | ---: | ---: | ---: | ---: |
| Direct ASGI | 5,604.52 | 4,801.90 | 4,801.90–5,604.52 | 1.00x |
| Starlette | 16,229.64 | 13,586.20 | 13,586.20–16,229.64 | 2.83–2.90x |
| FastAPI | 55,759.04 | 49,373.96 | 49,373.96–55,759.04 | 9.95–10.28x |
| Litestar | 38,434.10 | 35,783.36 | 35,783.36–38,434.10 | 6.86–7.45x |
| Agnara HTTP | 47,626.10 | 41,633.54 | 41,633.54–47,626.10 | 8.50–8.67x |

The direct reference itself moved by about 17% between medians, and individual
sample dispersion was material. Ratios therefore amplify baseline movement
and must not be read as precise portable constants. On this machine and this
single scenario, Agnara's absolute median was about 41.6–47.6 microseconds per
in-process request: below FastAPI, above Litestar and materially above minimal
Starlette. This does not establish production throughput, framework
superiority, performance on another system or a stable regression budget.

### Architectural interpretation

E6.9 asked whether Agnara should replace its direct ASGI adapter with a
Starlette dependency. The measurement confirms that minimal Starlette is a
useful lower-semantic-layer reference, not that adopting it would remove
Agnara's required capability invocation, binding, policy, result and problem
semantics. Adding Starlette would preserve most of those costs while coupling
the adapter to another framework. The direct ASGI decision in ADR 0006
therefore stands. Revisit only if a concrete missing feature or separately
profiled bottleneck changes that tradeoff.

### Sources

- https://pypi.org/project/fastapi/0.141.1/
- https://pypi.org/project/starlette/1.6.0/
- https://pypi.org/project/litestar/2.24.0/
- https://asgi.readthedocs.io/en/latest/

## MCP tool invocation

### Purpose

This benchmark measures a narrow warm in-process MCP `tools/call` boundary for
E7.9. It exists because a discovery-only timing is not invocation evidence, and
because `PERFORMANCE.md` names FastMCP as the comparison for MCP scenarios.
FastMCP is `MCPServer` in the pinned `mcp==2.2.0`; the v1 module now raises on
import.

It is not a production throughput benchmark and not a ranking. It excludes the
network, sockets, JSON-RPC framing, connection establishment, concurrency and
deployment configuration.

### Compared paths

Every scenario exposes the same tool: `echo(value: int) -> int`, called with
`{"value": 41}`, returning `structuredContent {"result": 41}`.

1. `direct_sdk` — a lowlevel official `Server` whose handler does the name
   check, the type check and the result construction by hand. It is the
   reference, not a usable framework.
2. `mcpserver_sync` — an official `MCPServer` tool declared with `def`.
3. `mcpserver_async` — the same tool declared with `async def`.
4. `agnara_mcp_sync` — `build_mcp_server` over a compiled capability declared
   with `def`.
5. `agnara_mcp_async` — the same capability declared with `async def`.

The sync/async split is the point of the design. `MCPServer` runs a
synchronous tool in an anyio worker thread, while Agnara runs a synchronous
handler inline and awaits an asynchronous one. Comparing only synchronous
tools would report that execution policy as dispatch cost.

Two semantic differences remain and are not normalized away:

- `MCPServer` derives and publishes an `outputSchema`, so at the client
  boundary its results are revalidated against jsonschema on every call.
  Agnara publishes none yet, by decision, so it pays nothing there and also
  offers the client nothing to validate.
- Agnara's text block carries the `{"result":41}` envelope ADR 0043 defines;
  the other two carry `41`. The pinned revision leaves that shape to the
  server.

Agnara's measured path additionally includes the declared-scope policy
evaluation ADR 0044 requires, compiled input validation, the empty DI
resolution scope, telemetry event construction and canonical result
projection.

### Measured boundaries

`handler`
: the registered `tools/call` handler alone, driven with a prebuilt request
  context. This is each framework's own dispatch cost. Server middleware,
  params validation and result validation are excluded for every scenario —
  including the `RequestStateBoundary` and OpenTelemetry middleware
  `MCPServer` installs by default, which run in `ServerRunner`.

`client`
: one complete call through the official in-process `Client`, which adds the
  client session, the direct dispatcher pair, server params validation, server
  middleware and result validation to every scenario.

Servers, plans and clients are built before timing. Correctness is checked
after every warmup and after the timer stops for every timed batch. The
garbage collector is disabled only around timed samples and restored
afterward. Scenario order rotates on every sample so no scenario permanently
owns the first or last position.

### Run

From the repository root, after `uv sync`:

```bash
uv run python benchmarks/mcp_tool_invocation.py
uv run python benchmarks/mcp_tool_invocation.py \
  --iterations 1000 --samples 9 --warmups 2 --json
```

The JSON contract records raw elapsed samples, nanoseconds per call, minimum,
median, mean, maximum and sample standard deviation for both boundaries, plus
the rotating order, SDK and Agnara versions, sampling controls, both
measurement boundaries, Git state, Python/GIL/platform/processor/clock
metadata and median ratios to `direct_sdk`.

### Recorded baseline

Two consecutive runs were retained instead of selecting the more favorable
one. They were measured under the pinned `mcp` 2.2.0.

A 2026-09-05 pair measured under `mcp` 2.1.1 stood here before #623 and
remains in Git history. It is not reproduced alongside these numbers: the two
pairs are not a before/after comparison. They share a host but not an
operating-system build, the `direct_sdk` reference itself moved 14% between
the two consecutive runs recorded here, and this benchmark claims no portable
ranking and no threshold. Reading a difference between the pairs as an effect
of the SDK upgrade is exactly the claim the method does not support.

```text
recorded at: 2026-10-22T12:58:52.785013+00:00 and 2026-10-22T12:59:18.312143+00:00
source base commit: bfd02c4eb263f3bcb398160db51c4408e0b0f046
dirty: false
command: uv run python benchmarks/mcp_tool_invocation.py --iterations 1000 --samples 9 --warmups 2 --json
platform: Windows 11 10.0.26300 (AMD64)
processor: Intel64 Family 6 Model 140 Stepping 1, GenuineIntel
logical CPU count: 8
Python: CPython 3.14.4
GIL enabled: true
timer: QueryPerformanceCounter(), 100 ns reported resolution
mcp 2.2.0, mcp-types 2.2.0, agnara 1.0.3, agnara-mcp 1.0.3
network / framing / concurrency: excluded
```

#### Handler boundary

| Scenario | First median ns/call | Second median ns/call | Observed median range | Ratio range to direct SDK |
| --- | ---: | ---: | ---: | ---: |
| `direct_sdk` | 4,941 | 5,834 | 4,941–5,834 | 1.00x |
| `mcpserver_sync` | 156,029 | 174,741 | 156,029–174,741 | 29.95–31.58x |
| `mcpserver_async` | 26,110 | 28,999 | 26,110–28,999 | 4.97–5.28x |
| `agnara_mcp_sync` | 32,250 | 39,973 | 32,250–39,973 | 6.53–6.85x |
| `agnara_mcp_async` | 30,634 | 38,387 | 30,634–38,387 | 6.20–6.58x |

#### Client boundary

| Scenario | First median ns/call | Second median ns/call | Observed median range | Ratio range to direct SDK |
| --- | ---: | ---: | ---: | ---: |
| `direct_sdk` | 196,086 | 222,635 | 196,086–222,635 | 1.00x |
| `mcpserver_sync` | 545,205 | 610,763 | 545,205–610,763 | 2.74–2.78x |
| `mcpserver_async` | 270,297 | 300,351 | 270,297–300,351 | 1.35–1.38x |
| `agnara_mcp_sync` | 252,309 | 267,802 | 252,309–267,802 | 1.20–1.29x |
| `agnara_mcp_async` | 254,951 | 277,506 | 254,951–277,506 | 1.25–1.30x |

### Reading these numbers

Dispersion is material, and larger in this pair than in the pair recorded
before it. Sample standard deviation reached 56% of the median at the client
boundary and 38% at the handler boundary, and exceeded 19% in nine
scenario-runs. The `direct_sdk` reference itself moved 14% between the two
runs at the client boundary and 18% at the handler boundary, and ratios
amplify that movement. Nothing here is a portable constant or a regression
threshold, and no difference smaller than this dispersion is a finding.

With that noise stated, three things are supported by the data:

1. At the handler boundary, `mcpserver_async`, `agnara_mcp_sync` and
   `agnara_mcp_async` stay the same order of magnitude: 5.0–5.3x, 6.5–6.9x and
   6.2–6.6x a hand-written handler that does none of their work. Agnara's
   compiled dispatch, scope policy, input validation, DI scope and canonical
   projection cost single-digit multiples of that handler, like `MCPServer`'s
   ergonomic tool path. Unlike the previous pair, these ranges do not overlap;
   the gap between them is nevertheless smaller than the dispersion stated
   above, so it is not read here as a difference between the two paths.
2. `mcpserver_sync` is an order of magnitude slower than every other scenario,
   and profiling attributes that to `anyio.to_thread.run_sync`. This is a
   worker-thread hop, not dispatch overhead, and it is a real cost for a
   synchronous tool.
3. At the client boundary the official client and dispatcher dominate every
   scenario, compressing the differences. Agnara's advantage over
   `mcpserver_async` there is within noise, and part of any remaining gap is
   the output validation Agnara does not yet give the client anything to do.

What the data does not support: a claim that Agnara is faster than FastMCP in
production, on another platform, under concurrency, over a network transport,
or once the MCP adapter publishes output schemas.

### Architectural interpretation

E7.9 asked whether invocation overhead justifies changing the adapter. It does
not. No hot path here is dominated by an Agnara abstraction that could be
removed without removing a documented guarantee, and no result approaches the
threshold `PERFORMANCE.md` sets for considering native acceleration. The
comparison's main actionable finding concerns the SDK's synchronous-tool
policy rather than Agnara's own code.

Revisit when MCP output-schema projection lands, when a network transport is
implemented, or when a concurrency benchmark exists — each changes the
measured path enough to invalidate this baseline.

### Sources

- https://pypi.org/project/mcp/2.2.0/
- https://github.com/modelcontextprotocol/python-sdk/tree/v2.2.0
- https://pypi.org/project/mcp/2.1.1/ (the release the run below was measured under)
- https://modelcontextprotocol.io/specification/2026-07-28/server/tools

## Telemetry overhead

### Purpose

E9.1 through E9.5 each declined to make a performance claim and deferred the
evidence to E9.6. This benchmark answers one question: what does an application
pay for the telemetry port, separated into what the port costs, what having any
observer costs, and what each OpenTelemetry adapter costs.

It supplies a reproducible baseline for E9.6. It is not a claim that one
workstation's latency applies to other Python builds or platforms, and it is
not a CI threshold.

### Compared configurations

Every scenario invokes the same compiled plan over the same minimal async
handler returning `42`. Only the registered hooks differ:

1. `no_hooks` — the baseline, and what most applications run.
2. `one_noop_hook` — a hook that is registered, validated and delivered to,
   and does nothing. This separates the cost of *having* an observer from the
   cost of what an observer does.
3. `four_noop_hooks` — the same, four times, for per-hook scaling.
4. `otel_metrics_hook` — the real `OpenTelemetryMetricsHook`.
5. `otel_tracing_hook` — the real `OpenTelemetryTracingHook`.
6. `otel_metrics_and_tracing` — both on one plan.

The plan, invocation, execution context and DI container are constructed once
before timing. Exporters are in-memory: this measures hook work, never network,
batching or serialization cost, so the adapter numbers are a floor rather than
a production figure.

Each scenario is warmed independently. The garbage collector is disabled only
during timed samples and restored afterward. Correctness is checked after every
untimed warmup and every timed batch. The JSON record retains every elapsed
sample.

### Run

From the repository root, after `uv sync`:

```bash
uv run python benchmarks/telemetry_overhead.py
uv run python benchmarks/telemetry_overhead.py \
  --iterations 50000 --samples 9 --warmups 3 --json
```

Unlike `runtime_invocation.py`, this benchmark imports the pinned development
OpenTelemetry SDK, because measuring the adapters is half the point.

### Recorded baseline

CPython 3.14.4, GIL enabled, Windows 11 (10.0.26200), Intel64 Family 6 Model
140 Stepping 1, 8 logical CPUs, `QueryPerformanceCounter()` at 1e-07 s
resolution. 9 samples x 20,000 iterations, 3 warmups. Recorded 2026-09-05.

| Scenario | min ns/op | median ns/op | stdev | over baseline |
| --- | ---: | ---: | ---: | ---: |
| `no_hooks` | 4,268 | 4,404 | 100 | — |
| `one_noop_hook` | 8,294 | 8,892 | 772 | +4,488 |
| `four_noop_hooks` | 11,062 | 11,794 | 622 | +7,390 |
| `otel_metrics_hook` | 17,934 | 20,266 | 1,328 | +15,863 |
| `otel_tracing_hook` | 40,211 | 41,282 | 3,053 | +36,878 |
| `otel_metrics_and_tracing` | 59,267 | 68,602 | 9,128 | +64,198 |

Read the adapter rows as an ordering, not as absolute costs: the stdev on the
combined row is 13% of its own median, and in-memory exporters understate a
real pipeline.

### What the measurement changed

The first run of this benchmark was taken against a runtime that built both
lifecycle events on every invocation, whether or not any hook was registered.
Measured in isolation on the same machine, that unconditional work was:

```text
uuid4().hex            1,009.6 ns
start event              361.2 ns
terminal event           504.2 ns
combined               2,177.5 ns
```

An application with no hooks paid all of it and could observe none of it,
because there was no hook to deliver the events to. `invoke` now skips
identity generation, tracking-ID resolution, clock reads and event
construction when `plan.hooks` is empty. PERFORMANCE.md puts "eliminate
unnecessary work" first; the benchmark came before the change, as AGENTS.md
requires. Recorded by ADR 0058.

### A/B evidence, and its limits

The change was measured with four order-balanced rounds. Rounds 1 and 3 ran
the unguarded build first, rounds 2 and 4 ran the guarded build first, because
a first attempt with a fixed order produced results confounded by machine
drift. Minimum ns/op per round, guarded minus unguarded:

| Scenario | R1 | R2 | R3 | R4 |
| --- | ---: | ---: | ---: | ---: |
| `no_hooks` | -2,909 | -4,363 | -3,295 | -4,323 |
| `one_noop_hook` | +3,495 | +887 | +2,810 | +1,273 |
| `four_noop_hooks` | +1,960 | +313 | -2,700 | +127 |
| `otel_metrics_hook` | +2,653 | -1,835 | +245 | -5,322 |
| `otel_tracing_hook` | +6,610 | -4,497 | +2,955 | +6,206 |
| `otel_metrics_and_tracing` | +4,345 | -4,173 | +169 | -3,560 |

**What this supports.** `no_hooks` is faster in every round, by roughly 2.9 to
4.4 microseconds. The direction is consistent, the magnitude is the same order
as the isolated component measurement above, and the mechanism is known.

**What this does not support.** Any claim about the hooked rows, in either
direction. Their per-round deltas swing by up to 11 microseconds and change
sign, which is larger than any effect three truthiness checks could produce.
The `one_noop_hook` row is positive in all four rounds, and that is reported
rather than explained: the code change cannot account for a microsecond-scale
regression there, so it is most likely an artefact of this machine, but this
benchmark cannot prove that. A quieter machine would be needed to say more.

Correctness, unlike performance, is not left to a benchmark:
`tests/unit/execution/test_unobserved_invocation.py` asserts that no identity,
tracking ID or clock read happens without hooks, that exactly one identity is
generated with them, and that every outcome still delivers an unchanged event
pair.

### Limits

One workstation, one interpreter build, GIL enabled. No portable ranking, no
throughput claim, no free-threading claim, no CI threshold, and no comparison
against another framework's telemetry. In-memory exporters mean the adapter
rows exclude everything a production pipeline adds.

## Runtime benchmark matrix

Recheck upstream eligibility for the exact build,
OS and architecture before materializing any lane.

| Candidate runtime | Comparison purpose | Eligibility |
| --- | --- | --- |
| CPython 3.14 conventional | Reference baseline | Existing baseline |
| CPython 3.15 conventional | Version comparison against 3.14 | Correctness validated first |
| CPython 3.15 + JIT | JIT on/off comparison | Only supported upstream builds/platforms |
| CPython 3.15 free-threaded | GIL/concurrency comparison against conventional 3.15 | Verified disabled GIL; separate core/ecosystem scope |

**Conditional extension, not an admitted matrix row:** CPython 3.15
free-threaded + JIT. Add it only after upstream support for both together is
verified and recorded; otherwise explicitly omit the combination. Listing
two independent CPython options is not proof that they compose.

Each paired measurement uses the **same commit, hardware, OS, workload,
iterations, warmups and external configuration**. Hold payloads, dependency
versions, server/workers, concurrency and measurement boundaries constant;
if a dependency must differ, label the result as a confounded comparison.
Record interpreter patch/build/compiler options, GIL/JIT state, commands,
environment, raw samples, correctness checks and memory measurement method.
Keep startup distinct from warmed execution and profiler runs distinct from
timing runs. Use the existing ordering/repetition methodology unchanged.

Never present different-machine results as runtime speedups, local findings
as portable claims, or a set of workloads as a universal ranking. No numbers,
results or new performance budgets are supplied by this plan. Existing
[budget definitions](#performance-budgets) remain unchanged.

## Python 3.15 support review

**P315-12 (#891). Recommend maintainer approval for conventional CPython
3.15 on the tested platforms.** The technical checks passed. The proposed
statement for review is “Requires Python >=3.14, tested on conventional
CPython 3.14 and 3.15.” This review leaves the support policy, minimum
version and release baseline unchanged pending an explicit decision.

The [3.14 CI run](https://github.com/Blandskron/agnara/actions/runs/52333457707)
and [3.15 validation run](https://github.com/Blandskron/agnara/actions/runs/52333457671)
both checked out integration commit `f9cc1abe6d3a09013892d81b84073ed4757f8d30`
for [candidate a295d67](https://github.com/Blandskron/agnara/commit/a295d678c91fc76c3c40802eefcf1ef1277c5472)
on base `e2449d1`. Counts are per platform and interpreter, before separate
browser runs. Import counts include seven editable workspace distributions.

| Platform | 3.14.11 passed / skipped | 3.15.3 final passed / skipped | 3.15 imports | 3.15 browser tests | Evidence |
| --- | ---: | ---: | ---: | ---: | --- |
| Linux x86-64 | 5008 / 36 | 5008 / 36 | 83 / 83 | 32 / 32 | [Linux job](https://github.com/Blandskron/agnara/actions/runs/52333457671/job/161858154466) |
| Windows AMD64 | 5008 / 36 | 5008 / 36 | 86 / 86 | 32 / 32 | [Windows job](https://github.com/Blandskron/agnara/actions/runs/52333457671/job/161858154301) |
| macOS arm64 | 5008 / 36 | 5008 / 36 | 83 / 83 | 32 / 32 | [macOS job](https://github.com/Blandskron/agnara/actions/runs/52333457671/job/161858154485) |

- **Coverage.** The full suites included architecture and public API
  checks. Installed-artifact tests exercised the seven local wheels in
  fresh environments using the test interpreter. Each conventional 3.15
  job also verified the wheel and source distribution inventory.
- **Skips.** All six suites deferred 32 browser checks. They passed in
  each 3.15 job and in the dedicated 3.14 browser job (15 plus 17).
  Two single-name module cases had no applicable ordering or duplicate
  mutation. Two release-readiness checks had empty evidence parameter
  sets. Neither empty set establishes release readiness.
- **Installation.** Locked installs succeeded with the GIL enabled.
  On all three 3.15 runners, msgspec 0.21.1, pydantic-core 2.46.5 and
  PyYAML 6.0.3 built from source. Account for native toolchains when
  reproducing the workspace. Wheel-only installation remains unverified.
- **Benchmark sanity.** All 16 runtime paths produced three positive
  finite elapsed samples on each 3.15 runner (200 iterations, one warmup).
  Inspect `runtime-paths.json`, `dependencies.json`, sync and build logs
  in the conventional evidence artifacts. The 3.14 budget job passed.
  No relative performance claim follows from these smoke measurements.
- **Scope.** Free-threaded support requires a separate decision. Windows
  3.15t used a reduced ecosystem suite. See the
  [platform limitations](docs/research/python-315-validation.md#free-threaded)
  and [approval criteria](ROADMAP.md#p315-12--support-declaration).

## Python 3.15 results

[#859](https://github.com/Blandskron/agnara/issues/859) implements the paired
conventional benchmark baseline defined in the
[Python 3.15 readiness plan](ROADMAP.md#p315-04--conventional-benchmark-baseline).
It follows the [P315-01 compatibility report](docs/research/python-315-validation.md#compatibility)
([#840](https://github.com/Blandskron/agnara/issues/840)), the
[P315-11 dependency matrix](docs/research/python-315-validation.md#dependencies)
([#839](https://github.com/Blandskron/agnara/issues/839)) and the
[P315-02 free-threaded validation](docs/research/python-315-validation.md#free-threaded)
([#854](https://github.com/Blandskron/agnara/issues/854)).

Python `>=3.14` remains the required CI and release baseline. Existing budgets
in [`docs/performance/budgets.json`](docs/performance/budgets.json) were not
modified. These paired same-runner results are baseline evidence, not a
portable ranking or official Python 3.15 support declaration (`P315-12`).

### Methodology and verified run

[`scripts/run_python_315_benchmarks.py`](scripts/run_python_315_benchmarks.py)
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

### Paired results (`3.15.3` / `3.14.11` ratio)

Median across the two rotated rounds per runner. Lower latency and memory are
better (`<1.000x` means `3.15.3` is faster or smaller than `3.14.11`).

#### Core runtime, startup and memory (`runtime_paths`, `runtime_invocation`, `frozen_value_type_memory`)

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

#### HTTP, MCP and telemetry adapters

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

### Key observations and follow-up leads

1. **Consistent `stream_open` slowdown on 3.15.3 across all three OSes**:
   `stream_open` regressed **`+58.0%` on Linux**, **`+37.2%` on Windows** and
   **`+56.9%` on macOS** (`streaming_unit` shifted `+19.6%` Linux, `+8.8%`
   macOS, `0.0%` Windows). `stream_per_item` and `stream_completion` did not
   regress similarly. See the [P315-07 profiles](#stream-opening-and-tachyon-profiles).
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

## CPython 3.15 sentinel experiment

**P315-10 (#889). Retain the two private object markers.** The named
sentinel improves debugger output and can narrow a typed union. Neither
current caller needs to copy or serialize the marker. Python 3.14.4 lacks
the builtin. A version-dependent fallback would give the same private
name different copying and typing behavior across supported interpreters.

| Probe | Fresh object | Module-level named sentinel on 3.15 |
| --- | --- | --- |
| Separate constructions | Distinct identities | Distinct even with the same name |
| Truth and representation | Truthy, includes address | Truthy, displays `_MISSING` |
| Shallow and deep copy | New identities | Original identity |
| Same-process pickle round trip | New identity | Original if the global name resolves to that instance |
| Direct JSON encoding | TypeError | TypeError |

A second sentinel named `_MISSING` looked identical in the debugger but
raised `PicklingError` because the global binding referred to the first.
Keep identity checks and do not expose these markers as wire values.

### DI and CLI behavior

The [resolver](packages/agnara/src/agnara/core/di/resolver.py) uses a
private marker on both singleton cache reads. The
[CLI target resolver](packages/agnara-cli/src/agnara_cli/_target.py) checks
each dotted attribute by identity. The experiment used the original markers
on Windows AMD64 CPython 3.14.4, 3.15.3 and 3.15.3t, then temporarily
substituted independent named sentinels in the two 3.15 processes. The
free-threaded interpreter reported the GIL disabled. These were sequential
behavior checks, not concurrency measurements.

For each configuration, two resolutions returned the identical value with
one provider call for each of `None`, `False`, `0`, an empty string and a
distinct object. CLI lookup preserved each value and raised `TargetError`
for a missing child. No change to cache contents, public signatures or
target diagnostics is needed.

### Typing and reproduction

With ty 0.0.77 targeting 3.15, an identity check on `int | _MISSING`
narrowed the branches to the sentinel and `int`. The 3.14 target reported
an unresolved builtin. The `int | object` control remained `object` on
both targets and failed the declared integer return. These synthetic
unions do not imply narrowing in the existing dynamically typed cache.

[Probes, results and checker diagnostics](docs/benchmarks/data/p315-10-windows.zip)
use checkout `35459df`. Extract outside the repository. From the checkout
install the two local packages with `uv pip install --target DIR --no-deps
packages/agnara packages/agnara-cli` into an empty directory. Set
`PYTHONPATH` to that directory and run the extracted `probe.py` under
each interpreter, using `-X gil=0` for 3.15t. Object addresses were
redacted in the archive. Run `ty check --python-version 3.15 --output-format concise`
with each of `plain.py` and `narrow.py` separately, then repeat with 3.14.
The negative controls intentionally produce the diagnostics described above.

## CPython 3.15 frozendict experiment

**P315-09 (#887). Retain MappingProxyType.** CPython 3.14.4 lacks the
`frozendict` builtin. On this Windows x64 host the frozen mapping used 32
fewer shallow bytes than a proxy plus its backing dictionary in both sizes.
Its median lookup was faster than a proxy over a copy in these samples.
Construction and equality varied with build and size. These isolated results
do not establish application throughput or justify a compatibility layer.

| Build | Keys | Form | Bytes | Build ns | Lookup ns | Equal ns | Copy ns | Warm hash ns |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 3.15 | 8 | view | 312 | 394.5 | 137.2 | 526.7 | 389.9 | — |
| 3.15 | 8 | snapshot | 312 | 469.8 | 82.8 | 446.9 | 365.4 | — |
| 3.15 | 8 | frozen | 280 | 463.1 | 75.2 | 376.3 | 92.3 | 151.0 |
| 3.15 | 128 | view | 3368 | 231.3 | 92.0 | 5140.3 | 1866.5 | — |
| 3.15 | 128 | snapshot | 3368 | 1901.3 | 100.1 | 4627.1 | 1294.0 | — |
| 3.15 | 128 | frozen | 3336 | 1577.0 | 71.3 | 5083.2 | 59.8 | 145.6 |
| 3.15t | 8 | view | 312 | 202.8 | 101.0 | 608.8 | 456.0 | — |
| 3.15t | 8 | snapshot | 312 | 514.2 | 106.2 | 565.7 | 411.9 | — |
| 3.15t | 8 | frozen | 280 | 556.9 | 90.3 | 513.3 | 87.3 | 142.4 |
| 3.15t | 128 | view | 3368 | 216.1 | 127.0 | 7671.1 | 1487.1 | — |
| 3.15t | 128 | snapshot | 3368 | 1452.5 | 107.6 | 7111.6 | 1405.8 | — |
| 3.15t | 128 | frozen | 3336 | 1572.9 | 87.4 | 7674.3 | 101.1 | 122.1 |

The input was a dense dictionary of string keys and integer values. **View**
wraps the input directly, **snapshot** wraps a shallow dictionary copy and
**frozen** calls `frozendict(d)`. Bytes count the wrapper and one backing
dictionary for proxies, even when shared. They exclude key and value objects.
Lookup reads the last key. Equality compares distinct equal mappings. Copy
times the method, which returns different types. Hashing follows warmup.

### Behavior and migration constraints

- Only the view reflected a replaced source entry. All three exposed later
  mutation of a nested list. A frozen mapping with that list raised
  `TypeError` on hashing. Equal frozen mappings with scalar values and
  reversed insertion order had equal hashes. The dict-backed proxies were
  unhashable. All three compared equal to equivalent dictionaries.
- Proxy `.copy()` returned a writable dict. Frozen `.copy()` and
  `copy.copy` returned the original object. Deep copy and pickle round trips
  produced distinct equal frozen objects for the scalar fixture. JSON
  decoded to an ordinary dict. Both proxies raised `TypeError` for direct
  JSON encoding, pickle, `copy.copy` and `copy.deepcopy`.
- Eight synchronized readers each checked 50,000 pairs of reads per form
  on both builds. There were no writers. This does not establish safety for
  concurrent mutation. The 3.15t process verified the GIL stayed disabled.
- The capability registry copies definitions before wrapping. Execution plans
  wrap locally built dependency and schema maps. Policy hints explicitly
  validate nested values and MCP tools build a private name index. These are
  snapshot candidates only. Preserve validation and inspect writable-copy
  callers and live views before any future ADR. A frozen shell cannot make
  contained objects immutable.

[Driver and raw samples](docs/benchmarks/data/p315-09-windows.zip) at
`df72731`, CPython 3.15.3, Windows AMD64. Extract to a writable directory.
Set `PYTHONHASHSEED=42` and `PYTHON_JIT=0`. Run `python measure.py gil`
with conventional 3.15.3 and `py -3.15t -X gil=0 measure.py nogil`
in a copy of the directory. Each replaces its corresponding JSON file.
Times are medians of nine rounds rotating form order, with 1,000 warmups
and 30,000 timed operations per cell per round in one process per build.
Treat small differences as host-specific observations.

## CPython 3.15 lazy imports

**P315-08 (#885). Retain eager imports.** On Windows x64, deferring imports
made unused package roots cheap. It did not improve end-to-end CLI help.
Eight alternating fresh process pairs produced byte-identical help output.
Median launch through exit took 235.0 ms eager and 244.7 ms lazy, including
filter setup. The small HTTP startup difference below came with a higher
traced peak. This single host does not justify changing import semantics.

| Fresh process task | Eager / lazy ms | Eager / lazy peak MiB | Eager / lazy loaded modules |
| --- | ---: | ---: | ---: |
| CLI root | 154.03 / 0.44 | 11.64 / 0.13 | 293 / 53 |
| HTTP root | 183.27 / 0.45 | 12.95 / 0.13 | 303 / 53 |
| MCP root | 676.16 / 0.49 | 39.35 / 0.13 | 670 / 53 |
| Telemetry root | 147.93 / 0.48 | 10.92 / 0.13 | 278 / 53 |
| CLI import through help | 170.15 / 168.37 | 12.20 / 12.50 | 294 / 306 |
| HTTP example through lifespan startup | 201.09 / 193.45 | 13.00 / 13.45 | 305 / 311 |

Table values are medians of six alternating pairs inside fresh interpreters
after setup. Module counts include interpreter defaults. Two separate pairs
measured peak Python allocations with tracemalloc, excluding interpreter
startup. HTTP timing includes registration, compilation, container startup
and lifespan entry. The memory probe also includes shutdown. Every HTTP run
produced the same four capability IDs in the same order. Root imports never
access exports. For example, lazy MCP deferred the SDK, Pydantic and
OpenTelemetry until later use. Root timings exclude that deferred cost.

### Semantics and reproduction

- Synthetic fixtures shifted a missing dependency error from import to first
  access and delayed a registration side effect. A two-module cycle that
  failed eagerly resolved under deferral. Eight simultaneous readers saw one
  side effect and shared object identities for both the fixture and MCP
  invoker in each mode. This was a GIL-enabled smoke test.
- CPython 3.14.4 rejected `lazy import json` at parse time and lacked
  `sys.set_lazy_imports`. Keep 3.15 syntax out of shipped modules. Leave the
  kernel and global import policy untouched.
- [Drivers, dependency pins and samples](docs/benchmarks/data/p315-08-windows.zip)
  use CPython 3.15.3 with JIT off at `1caa86e`. Extract outside the checkout.
  In a fresh environment install the archived requirements and editable
  packages from `packages/` for agnara, agnara-cli, agnara-http, agnara-mcp
  and agnara-telemetry. From repository root run the extracted `run.py`,
  `controls.py` and `report.py` with that interpreter. Use a copy because
  the first two overwrite adjacent JSON. The lazy arm enables mode `all`
  with an importer filter limited to the CLI and three adapter trees.
  Direct CLI wall timing filters only the CLI. No network service is started.
- Both arms used the same wheel-compatible environment. The locked
  pydantic-core 2.46.5 lacked a usable wheel here. The experiment used
  2.50.5 with Pydantic 2.14.4 and other versions recorded in the archive.
  These results do not validate the locked dependency matrix.

## CPython 3.15 JIT experiment

**P315-06 (#883). Keep the JIT optional.** On this Windows 11 x64 host,
both Agnara invocation paths took longer with the JIT enabled in all six
pairs. The direct async handler improved. These observations do not establish
a default for other builds, hosts or applications.

| Measurement | Off | On | Paired on/off median | Range |
| --- | ---: | ---: | ---: | ---: |
| Fresh process and import (ms) | 160.93 | 157.11 | 0.979 | 0.938–0.993 |
| Direct async handler (ns/op) | 72.82 | 65.70 | 0.919 | 0.861–0.933 |
| Canonical invoke result (ns/op) | 6993.48 | 7856.66 | 1.113 | 1.064–1.181 |
| Compiled invoke (ns/op) | 5188.98 | 5782.79 | 1.114 | 1.083–1.137 |

[Driver and raw samples](docs/benchmarks/data/p315-06-windows.zip)
(executable paths shortened). Extract outside the checkout. From repository
root at `eb06fb8`, run `python path/to/jit.py` with the conventional Windows
CPython 3.15.3 AMD64 build (MSC 1952) and `py -3.15t` available. The driver
writes `jit.json` in the working directory. Probes outside the timers confirmed
GIL enabled and JIT available with `PYTHON_JIT=0` and `1` respectively disabling
and enabling it. The 3.15.3 free-threaded build reported GIL off and JIT
unavailable even when requested, so it was ineligible for a paired comparison.

Six pairs alternate order, starting with off. Each mode times a fresh process
importing `agnara.execution` through exit (OS caches retained), then runs
`benchmarks/runtime_invocation.py --iterations 20000 --samples 7 --warmups 3 --json`
in another process. Off and on are medians across rounds using each round's
median sample for warm workloads. Ratios are computed within pairs first.
The small startup difference includes process scheduling and import costs.

## Free-threaded core results

[P315-05, run 51508585846](https://github.com/Blandskron/agnara/actions/runs/51508585846)
compared conventional CPython 3.15.3 with 3.15.3t (`-X gil=0`) at
`b2a358e2f91455b1c68146735c96ea18c8aeee78`. Each OS paired both interpreters
on one runner with the same core wheel, reversing order in round two.
The [workflow](.github/workflows/python-315t-benchmarks.yml) reproduces the
commands. Its three artifacts contain 48 JSON files across four programs.

### Throughput at equal thread counts

Each cell lists **1 / 2 / 4 threads**. For each round divide conventional
median ns/op by free-threaded median ns/op (five samples per configuration),
then take the median of the two ratios. Above 1 means more operations per
second with the GIL disabled. This compares builds at equal concurrency,
not scaling against a one-thread baseline.

| Workload | Linux | Windows | macOS |
| --- | --- | --- | --- |
| CPU checksum | 1.045 / 2.128 / 2.390 | 1.026 / 1.643 / 2.339 | 1.112 / 2.150 / 3.002 |
| Concurrent DI | 0.898 / 1.452 / 1.500 | 0.850 / 1.481 / 1.340 | 0.794 / 2.320 / 3.097 |
| Store contention | 0.886 / 1.396 / 1.510 | 0.791 / 1.144 / 1.195 | 0.733 / 2.212 / 2.458 |
| Frozen registry reads | 0.499 / 0.342 / 0.255 | 0.622 / 0.404 / 0.187 | 0.600 / 0.454 / 0.505 |
| Shared compiled invocation | 0.853 / 1.546 / 1.463 | 0.828 / 1.253 / 1.763 | 0.611 / 2.568 / 3.325 |

The [harness](benchmarks/free_threading_concurrency.py) checks batch results.
All 12 concurrency records matched the expected build and GIL states before
and after execution. All 180 workload/thread groups reported the expected
worker flags, including zero enabled workers on the free-threaded side.

### Single-thread time and memory

Here the ratio is **3.15t / 3.15** for elapsed time or bytes, so above 1
means higher cost. Use the same two-round aggregation, taking the median
sample time within each round and the reported bytes for memory.

| Metric | Linux | Windows | macOS |
| --- | ---: | ---: | ---: |
| runtime_invocation compiled_invoke | 1.117 | 1.087 | 1.049 |
| runtime_paths stream_open | 1.114 | 1.069 | 1.069 |
| tracemalloc peak, 256-entry registry | 1.062 | 1.060 | 1.105 |
| Frozen slotted allocation bytes | 1.008 | 1.008 | 1.008 |

Shared invocation gained throughput at four threads on all three runners,
while frozen registry reads lost throughput at every count. Investigate
the read path separately before attributing the loss to synchronization.
Two rounds cannot establish a portable ranking or a new budget.

The workflow measured core only on all platforms. No adapter timings were
collected. The [dependency audit](docs/research/python-315-validation.md#dependencies)
records Windows 3.15t blockers for MCP (`pywin32`) and A2A (`cryptography`).
These observations neither change support status nor measure the 3.14 to
3.15 version regression.

## Stream opening and Tachyon profiles

[P315-07](https://github.com/Blandskron/agnara/issues/865) investigated the
[version comparison](#python-315-results). On this Windows x64 host, opening
a stream took longer on conventional 3.15 in three of four rounds. Entering an
async context through an exit stack was slower in every round. This makes
context entry a candidate for a controlled experiment. The measurements do
not establish a single cause.

### Unprofiled controls

Both builds used the GIL. Each cell is the ratio of 3.15.3 to 3.14.4 median
ns/op in a pair of fresh processes. The first interpreter alternated by round,
starting with 3.14. Each process warmed up 500 operations, then ran 11 batches
of 3,000 with cyclic GC disabled during each batch. Preparation and cleanup
are outside the stream opening timer.

| Workload | Round 1 | Round 2 | Round 3 | Round 4 | Median ratio |
| --- | ---: | ---: | ---: | ---: | ---: |
| stream_open | 0.922 | 1.112 | 1.335 | 1.251 | 1.182 |
| stack_enter | 1.584 | 4.087 | 1.991 | 3.365 | 2.678 |
| stack_callback | 0.816 | 1.178 | 0.717 | 0.846 | 0.831 |

The [driver](scripts/profile_python_315.py) reuses the runtime benchmark's
opening batch. The controls use prebuilt stacks and no-op managers to isolate
`enter_async_context` and registering an async generator close callback.
The callback control did not consistently slow down. Do not subtract these
independent timings or extrapolate them to other hosts. This local baseline
uses 3.14.4, whereas P315-04 used 3.14.11.

### Sampling and reproduction

The [raw evidence](docs/benchmarks/data/p315-07-windows.zip) contains
`runs.jsonl` (24 unprofiled controls followed by 10 plain/sampled pairs)
and ten collapsed profiles. Source base `17cf97e`, conventional Windows AMD64
builds `23116f9` (3.14.4) and `3c3c05e` (3.15.3), with CPython 3.15.3's
bundled Tachyon. Use a local child process with sampling permission, from
the repository root. Run the first command with each interpreter for the
controls, then both commands on 3.15 for each profile workload below.

```console
python -m scripts.profile_python_315 --workload stream_open --iterations 3000 --samples 11
python -m profiling.sampling run -r 1000 --collapsed -o stream_open.txt -m scripts.profile_python_315 --workload stream_open --iterations 3000 --samples 11
```

Core runs need only the installed kernel. Binding and HTTP use the local
HTTP adapter. The MCP projection used the local MCP adapter, SDK 2.2.0,
Pydantic 2.14.4 and pydantic-core 2.50.5 in an isolated environment after
the locked Windows native build failed. These adapter observations are
exploratory. No SDK was added to core.

The sampler requested a 1,000 microsecond wall interval. Count each frame
once per stack weighted by its terminal sample count, ignoring line numbers.
Include stacks inside `measure`, excluding imports with `importlib` frames.
For streams additionally require `open_batch` to exclude setup and cleanup.
Other workloads can include fixture setup and warmup. The last column divides
the instrumented batch median by the separate plain median on 3.15. Ratios
below one illustrate run noise. Only the unprofiled controls above inform
the version comparison.

| Workload | Selected inclusive frame | Samples / retained | Profiler error rate (%) | Sampled / plain |
| --- | --- | ---: | ---: | ---: |
| stream_open | AsyncExitStack.enter_async_context | 455 / 1307 | 25.24 | 1.05 |
| compiled_invoke | ExecutionContext.__init__ | 445 / 987 | 10.09 | 1.72 |
| di_ten | runtime.invoke | 462 / 837 | 28.56 | 1.16 |
| policy_three | ExecutionContext.__init__ | 168 / 360 | 25.96 | 0.90 |
| idempotency_miss | runtime.invoke | 619 / 1281 | 26.97 | 1.20 |
| nested_depth_three | CapabilityRuntime.invoke_result | 9507 / 10551 | 17.90 | 1.19 |
| http | _serialize_success | 292 / 301 | 4.39 | 0.93 |
| binding | _bind_request | 474 / 595 | 3.78 | 1.05 |
| telemetry | _observe_invocation | 386 / 969 | 21.27 | 0.95 |
| mcp | project_mcp_result | 717 / 764 | 16.13 | 0.83 |

### Experiments to evaluate separately

- **Stream lifecycle.** `contextlib._lookup_special` appeared in 391 of 1,307
  opening samples. Compare a specialized dependency-free entry path with
  the existing stack while testing cancellation, partial entry failures,
  generator closure and reverse-order cleanup.
- **Invocation.** Compare context construction against schema validation,
  DI and policy work using matched inputs. Separate plan construction from
  store misses and measure each nesting depth. Keep principal isolation and
  policy order fixed. Compare no hooks with one no-op observer to isolate
  telemetry dispatch.
- **Adapters.** Query parsing appeared in 207 binding samples. HTTP JSON
  conversion appeared in 172 HTTP samples and MCP JSON copying in 294 MCP
  samples. Vary payload size while retaining validation, redaction and
  independent result ownership. These are projection costs without networking.

Sampling errors and run variance limit attribution. No runtime optimization,
budget change or Python support declaration follows from these observations.
