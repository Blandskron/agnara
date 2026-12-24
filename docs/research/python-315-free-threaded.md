# P315-02 independent CPython 3.15t validation

[#854](https://github.com/Blandskron/agnara/issues/854) tracks the independent
free-threaded CPython 3.15t validation specified in the
[Python 3.15 readiness plan](python-315-readiness.md#p315-02--cpython-315-free-threaded).
It builds on the [P315-03 concurrency ownership audit](python-315-concurrency.md)
([#841](https://github.com/Blandskron/agnara/issues/841)), the
[P315-11 dependency matrix](python-315-dependencies.md)
([#839](https://github.com/Blandskron/agnara/issues/839)) and the
backend-independent A2A nesting ceiling fix
([#851](https://github.com/Blandskron/agnara/issues/851),
[PR #853](https://github.com/Blandskron/agnara/pull/853)).

Python `>=3.14` remains the required CI and release baseline. Passing these
research lanes does not promote free-threaded Python in
[`docs/MATURITY.md`](../MATURITY.md) or establish an official Python 3.15
support claim (`P315-12`).

## Lane separation and GIL invariants

The [experimental workflow](../../.github/workflows/python-315-validation.yml)
runs two independent free-threaded lanes alongside the conventional
[P315-01 lane](python-315-compatibility.md) across Linux x86-64, Windows x64
and macOS arm64:

1. **`CPython 3.15t Core` (`freethreaded-core`)**: implemented by
   [`scripts/verify_python_315t_core.py`](../../scripts/verify_python_315t_core.py).
   Builds only the `agnara` wheel, verifies `Requires-Dist` is empty, installs
   that wheel into a clean-room `3.15.3t` virtual environment with `--no-index`
   and `--no-deps`, verifies all 126 governed public exports across the seven
   `agnara` modules resolve outside the workspace checkout with
   `sys._is_gil_enabled() is False` **before** any test tooling is installed,
   then installs only the locked `pytest` runner packages and executes
   `tests/unit` (including
   [`tests/unit/test_free_threading_concurrency.py`](../../tests/unit/test_free_threading_concurrency.py))
   and the stdlib-only architecture checks under `python -X gil=0` with
   `AGNARA_REQUIRE_GIL_DISABLED=1`.
2. **`CPython 3.15t Ecosystem` (`freethreaded-ecosystem`)**: evaluates the full
   86-distribution workspace lock via
   [`scripts/record_python_315_dependencies.py`](../../scripts/record_python_315_dependencies.py)
   (`--mode freethreaded`), builds all seven wheels and seven sdists, and runs
   adapter, host-integration, property, clean-room wheel consumer and Chromium
   browser conformance suites under `python -X gil=0` with
   `AGNARA_REQUIRE_GIL_DISABLED=1`.

Every workload asserts `bool(sysconfig.get_config_var("Py_GIL_DISABLED"))` and
`sys._is_gil_enabled() is False` before imports, inside worker threads during
concurrent execution and after teardown. No step forces `-X gil=1`.

## Verified cross-platform run

[Run 51058504626](https://github.com/Blandskron/agnara/actions/runs/51058504626)
tested branch commit `c878688a0c103487987e7bfdfca3fa8e89b3255c` (merged into
`develop` as `62d7a7e`; PR test merge commit `4f6c514`) on 2026-12-22 with
`uv 0.14.0` and final CPython 3.15.3 free-threading builds (`Py_GIL_DISABLED=1`).
All nine jobs in the workflow — three conventional `3.15.3`, three
`3.15.3t Core` and three `3.15.3t Ecosystem` — completed green (`rc=0`).

### 1. Core lane (`agnara` stdlib-only kernel)

| Runner | Interpreter build & ABI | Core wheel `Requires-Dist` | Clean-room public exports (`GIL=False`) | Accounted test tooling | Core + stdlib architecture suite (`-X gil=0`) | Raw evidence |
| --- | --- | --- | --- | --- | --- | --- |
| [Linux x86-64, glibc 2.43](https://github.com/Blandskron/agnara/actions/runs/51058504626/job/157648436581) | CPython 3.15.3t (GCC 15.2.0), `cpython-315t-x86_64-linux-gnu` | `[]` (none) | 126 exports across 7 `agnara.*` modules | `pytest==9.1.1`, `iniconfig==2.3.0`, `packaging==26.3`, `pluggy==1.6.0`, `pygments==2.21.0` | **1,222 passed** in 4.84 s (`0` failed) | [Linux Core artifact](https://github.com/Blandskron/agnara/actions/runs/51058504626/artifacts/17547735089) |
| [Windows Server 2025 x64](https://github.com/Blandskron/agnara/actions/runs/51058504626/job/157648436656) | CPython 3.15.3t (`v3.15.3:3c3c05e`, MSC 1952), `cp315t-win_amd64` | `[]` (none) | 126 exports across 7 `agnara.*` modules | Same 5 packages + `colorama==0.4.6` | **1,222 passed** in 3.97 s (`0` failed) | [Windows Core artifact](https://github.com/Blandskron/agnara/actions/runs/51058504626/artifacts/17545559652) |
| [macOS 26.7.3 arm64](https://github.com/Blandskron/agnara/actions/runs/51058504626/job/157648436337) | CPython 3.15.3t (`v3.15.3:3c3c05ec04b`, Clang 21.0.0), `cpython-315t-darwin` | `[]` (none) | 126 exports across 7 `agnara.*` modules | `pytest==9.1.1`, `iniconfig==2.3.0`, `packaging==26.3`, `pluggy==1.6.0`, `pygments==2.21.0` | **1,222 passed** in 6.71 s (`0` failed) | [macOS Core artifact](https://github.com/Blandskron/agnara/actions/runs/51058504626/artifacts/17547880040) |

Multi-threaded barrier regressions in
[`tests/unit/test_free_threading_concurrency.py`](../../tests/unit/test_free_threading_concurrency.py)
exercise eight real OS threads with `threading.Barrier` under `-X gil=0`:

- concurrent `CapabilityRegistry` registration, duplicate detection before
  freeze, `freeze()` publication and concurrent read-only snapshot access plus
  post-freeze refusal;
- concurrent execution of shared immutable `Agnara.compile()` snapshots,
  `DIRegistry` bindings and `ExecutionPlan` instances across threads (each
  worker thread owning its event loop, `DIContainer` and `CapabilityRuntime`
  per the lifecycle contract), verifying principal isolation, pre-effect and
  pre-dependency policy denial, nested `CapabilityInvoker` composition and
  ordered `INVOCATION` → `SINGLETON` teardown;
- monotonic deadline expiry (`FailureCode.TIMEOUT`) and explicit owner task
  cancellation (`CancelledError` propagation) across threads with deterministic
  generator resource cleanup and zero leaked asyncio tasks;
- cross-thread contention, handler-failure reservation abandonment and
  consistent receipt/execution-identity replay on a shared
  `InMemoryIdempotencyStore`.

### 2. Ecosystem / adapters lane

| Runner | Installed & `GIL=False` | Pytest ecosystem suite (`-X gil=0`) | Chromium UI / Explorer (`-X gil=0`) | Packaging (`hatchling==1.33.0`) | Raw evidence |
| --- | --- | --- | --- | --- | --- |
| [Linux x86-64, glibc 2.43](https://github.com/Blandskron/agnara/actions/runs/51058504626/job/157648436508) | 83 of 83 (`0` GIL re-enabled) | **4,980 passed, 36 skipped** in 125.12 s (`0` failed) | **32 passed** in 25.44 s | 7 wheels and 7 sdists built and verified | [Linux Ecosystem artifact](https://github.com/Blandskron/agnara/actions/runs/51058504626/artifacts/17548015302) |
| [Windows Server 2025 x64](https://github.com/Blandskron/agnara/actions/runs/51058504626/job/157648436472) | 78 of 86 (`0` GIL re-enabled, `8` blocked) | **2,752 passed, 32 skipped** in 60.26 s (`0` failed across installed layers) | **32 passed** in 27.45 s | 7 wheels and 7 sdists built | [Windows Ecosystem artifact](https://github.com/Blandskron/agnara/actions/runs/51058504626/artifacts/17547297899) |
| [macOS 26.7.3 arm64](https://github.com/Blandskron/agnara/actions/runs/51058504626/job/157648436574) | 83 of 83 (`0` GIL re-enabled) | **4,980 passed, 36 skipped** in 192.06 s (`0` failed) | **32 passed** in 30.92 s | 7 wheels and 7 sdists built and verified | [macOS Ecosystem artifact](https://github.com/Blandskron/agnara/actions/runs/51058504626/artifacts/17548540379) |

### Per-surface ecosystem matrix (`3.15.3t`, `-X gil=0`)

A passing core cell does not promote blocked adapter cells. Each adapter and
host/schema fixture has its own platform outcome:

| Surface / fixture | Linux x86-64 `3.15t` | Windows x64 `3.15t` | macOS arm64 `3.15t` | Notes and attribution |
| --- | --- | --- | --- | --- |
| `agnara` (core kernel) | `PASS` | `PASS` | `PASS` | Verified in both isolated clean-room Core and full Ecosystem lanes. |
| `agnara-http` (ASGI, SSE, WebSockets, OpenAPI, Swagger/ReDoc/Scalar, Explorer) | `PASS` | `PASS` | `PASS` | Includes RFC 6455 WebSocket loopback and 32 Chromium conformance tests on all three OSes. |
| `agnara-events` (CloudEvents 1.0, settlement, AsyncAPI 3.1.0) | `PASS` | `PASS` | `PASS` | Zero broker dependencies; Hypothesis adversarial property lane also passed. |
| `agnara-telemetry` + `opentelemetry-sdk==1.45.2` | `PASS` | `PASS` | `PASS` | Tracing, metrics and FastAPI nested-span integration passed with `GIL=False`. |
| `agnara-cli` | `PASS` | `PASS` (excluding `doctor` MCP metadata check) | `PASS` | Scaffolding, manifest, `apps`, `inspect`, `graph`, `context` and `schema openapi` passed on all three OSes; `test_doctor.py` requires `agnara-mcp` metadata on Windows. |
| `agnara-mcp` + `mcp==2.2.0` | `PASS` | `BLOCKED` (`pywin32==312`) | `PASS` | `pywin32==312` publishes no `cp315t` wheel or `sdist` on Windows; full in-process, stdio subprocess and clean-room wheel suites passed on Linux and macOS. |
| `agnara-a2a` + `a2a-sdk==1.3.0` | `PASS` | `BLOCKED` (`cryptography==50.0.1`) | `PASS` | With [#851](https://github.com/Blandskron/agnara/issues/851) fixed, full surface, loopback, disconnect recipe and clean-room wheel suites pass on Linux and macOS under pure-Python `protobuf==7.36.2`. Windows is blocked before collection because `cryptography==50.0.1` lacks a `cp315t`/`abi3t` wheel and fails default MSVC OpenSSL discovery from `sdist`. |
| Host fixtures (`starlette==1.6.0`, `fastapi==0.141.1`, `litestar==2.24.0`, `django==6.1.1`) | `PASS` | `PASS` | `PASS` | Includes clean-room wheel embedding consumers for Starlette and FastAPI on all three OSes. |
| Persistence fixture (`sqlalchemy==2.0.54` + SQLite) | `PASS` | `PASS` | `PASS` | Resolves `py3-none-any` wheel on `cp315t`; commit/rollback and cancellation cleanup passed on all three OSes. |
| Schema experiments (`pydantic==2.13.5` / `pydantic-core==2.46.5`, `msgspec==0.21.1`) | `PASS` | `PASS` | `PASS` | Both C/Rust extensions built `cp315t` wheels from `sdist` and passed with `GIL=False` on all three OSes. |
| Property / adversarial fuzzing (`hypothesis==6.168.0`, `jsonschema==4.26.0`) | `PASS` | `PASS` | `PASS` | `hypothesis` (`cp315-abi3t`) and `rpds-py` (`cp315t`) kept `GIL=False` across all bounded property suites. |

## Boundaries and remaining gates before `P315-12`

- Lifecycle confinement remains unchanged: one `DIContainer` and
  `CapabilityRuntime` belong to one owning event loop (`P315-03`); cross-thread
  sharing applies to immutable compiled registries/plans and thread-synchronized
  stores such as `InMemoryIdempotencyStore`.
- Windows `3.15t` support for `agnara-mcp` and `agnara-a2a` remains blocked on
  upstream `cp315t`/`abi3t` wheels for `pywin32` and `cryptography`.
- Performance and profiling work packages (`P315-04`, `P315-05`, `P315-07`) and
  optional 3.15 language-feature evaluations (`P315-06`, `P315-08`..`P315-10`)
  precede any `P315-12` support review.
