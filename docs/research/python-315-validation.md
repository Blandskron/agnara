# Python 3.15 validation evidence

[Support criteria](../../QUALITY_GATES.md#python-support-gate) · [Measurements](../../PERFORMANCE.md#python-315-results)

The raw evidence linked here is stored as CI artifacts. Opening one needs a
signed-in GitHub account, and GitHub deletes them between 10 and 22 March 2027.
[#935](https://github.com/Blandskron/agnara/issues/935) tracks a permanent copy.

## Dependencies

P315-11

The [compatibility workflow](../../.github/workflows/python-315-validation.yml)
evaluates the locked workspace across Linux, Windows and macOS in separate
conventional (`3.15.3`) and free-threaded (`3.15.3t`) lanes. It records the
interpreter, platform and ABI, installer output, wheel tags, GIL state before
and after import, and integration and packaging results for the same checkout.

[#839](https://github.com/Blandskron/agnara/issues/839) tracks this matrix under
the [readiness plan](https://github.com/Blandskron/agnara/blob/v1.1.0/ROADMAP.md#p315-11--dependency-compatibility-matrix).
Codex collected the conventional `3.15.3` cells that feed the
[conventional validation](python-315-validation.md#compatibility); `gemini-cli` collected
the separate free-threaded `3.15.3t` cells that feed the
[P315-02 free-threaded validation](python-315-validation.md#free-threaded) and the
[concurrency audit](python-315-validation.md#concurrency). Python `>=3.14` remains the
minimum requirement. See the [approved conventional CPython 3.14 and 3.15
matrix](../../PERFORMANCE.md#python-315-support-review). CPython 3.15t is experimental.

### Verified conventional run

The [experimental run](https://github.com/Blandskron/agnara/actions/runs/48623948801)
tested merge SHA `641fbb52a1d1fb97e3d913e0361d8627126cab48` on
2026-12-10. All three runners used conventional CPython 3.15.3 final and
uv 0.13.14. The GIL was enabled in the interpreter and checked before and
after each isolated import. The job and artifact links retain the full
interpreter build strings, wheel tags and installer logs.

| Runner | Interpreter ABI | SQLite | Installed and imported | Raw evidence |
| --- | --- | --- | --- | --- |
| [Linux x86-64, glibc 2.43](https://github.com/Blandskron/agnara/actions/runs/48623948801/job/149429635415) | `cpython-315-x86_64-linux-gnu` | 3.46.1 | 83 of 83 | [Linux artifact](https://github.com/Blandskron/agnara/actions/runs/48623948801/artifacts/16443217698) |
| [Windows Server 2025 x64](https://github.com/Blandskron/agnara/actions/runs/48623948801/job/149429634936) | `cp315-win_amd64` | 3.53.4 | 86 of 86 | [Windows artifact](https://github.com/Blandskron/agnara/actions/runs/48623948801/artifacts/16442309520) |
| [macOS 26.7.2 arm64](https://github.com/Blandskron/agnara/actions/runs/48623948801/job/149429635330) | `cpython-315-darwin` | 3.53.4 | 83 of 83 | [macOS artifact](https://github.com/Blandskron/agnara/actions/runs/48623948801/artifacts/16443733528) |

The [run's artifact list](https://github.com/Blandskron/agnara/actions/runs/48623948801#artifacts)
contains a `dependencies.json`, `sync.log` and `build.log` for each runner.

### Conventional locked dependency results

Each populated cell records successful resolution, installation and the
isolated import of the named module. The code indicates the installed
artifact's origin. **W** is a resolved wheel, **S** is an sdist built into a
wheel during the clean sync, and **E** is a workspace package installed
editable. **—** means a platform marker excluded the dependency. The
virtual workspace root has no distribution. `httpx2-jsfetch` is selected
for Emscripten, outside these native runner targets.

| Distribution | Version | Import | Linux | Windows | macOS |
| --- | --- | --- | --- | --- | --- |
| `a2a-sdk` | `1.3.0` | `a2a` | W | W | W |
| `agnara` | `1.0.4` | `agnara` | E | E | E |
| `agnara-a2a` | `1.0.4` | `agnara_a2a` | E | E | E |
| `agnara-cli` | `1.0.4` | `agnara_cli` | E | E | E |
| `agnara-events` | `1.0.4` | `agnara_events` | E | E | E |
| `agnara-http` | `1.0.4` | `agnara_http` | E | E | E |
| `agnara-mcp` | `1.0.4` | `agnara_mcp` | E | E | E |
| `agnara-telemetry` | `1.0.4` | `agnara_telemetry` | E | E | E |
| `annotated-doc` | `0.0.5` | `annotated_doc` | W | W | W |
| `annotated-types` | `0.8.0` | `annotated_types` | W | W | W |
| `anyio` | `4.15.0` | `anyio` | W | W | W |
| `asgiref` | `3.12.1` | `asgiref` | W | W | W |
| `attrs` | `26.1.0` | `attrs` | W | W | W |
| `certifi` | `2026.10.19` | `certifi` | W | W | W |
| `cffi` | `2.1.1` | `cffi` | W | W | W |
| `charset-normalizer` | `3.5.2` | `charset_normalizer` | W | W | W |
| `click` | `8.5.0` | `click` | W | W | W |
| `colorama` | `0.4.6` | `colorama` | — | W | — |
| `cryptography` | `50.0.1` | `cryptography` | W | W | W |
| `django` | `6.1.1` | `django` | W | W | W |
| `faker` | `40.38.0` | `faker` | W | W | W |
| `fastapi` | `0.141.1` | `fastapi` | W | W | W |
| `google-api-core` | `2.43.2` | `google.api_core` | W | W | W |
| `google-auth` | `2.62.0` | `google.auth` | W | W | W |
| `googleapis-common-protos` | `1.76.0` | `google.rpc.status_pb2` | W | W | W |
| `greenlet` | `3.5.5` | `greenlet` | W | W | W |
| `h11` | `0.16.0` | `h11` | W | W | W |
| `httpcore` | `1.0.9` | `httpcore` | W | W | W |
| `httpcore2` | `2.12.0` | `httpcore2` | W | W | W |
| `httpx` | `0.28.1` | `httpx` | W | W | W |
| `httpx2` | `2.12.0` | `httpx2` | W | W | W |
| `hypothesis` | `6.168.0` | `hypothesis` | W | W | W |
| `idna` | `3.19` | `idna` | W | W | W |
| `iniconfig` | `2.3.0` | `iniconfig` | W | W | W |
| `json-rpc` | `1.15.0` | `jsonrpc` | W | W | W |
| `jsonschema` | `4.26.0` | `jsonschema` | W | W | W |
| `jsonschema-specifications` | `2025.9.1` | `jsonschema_specifications` | W | W | W |
| `litestar` | `2.24.0` | `litestar` | W | W | W |
| `litestar-htmx` | `0.5.0` | `litestar_htmx` | W | W | W |
| `markdown-it-py` | `4.2.0` | `markdown_it` | W | W | W |
| `mcp` | `2.2.0` | `mcp` | W | W | W |
| `mcp-types` | `2.2.0` | `mcp_types` | W | W | W |
| `mdurl` | `0.1.2` | `mdurl` | W | W | W |
| `msgspec` | `0.21.1` | `msgspec` | S | S | S |
| `multidict` | `6.9.1` | `multidict` | W | W | W |
| `multipart` | `2.0.0` | `multipart` | W | W | W |
| `opentelemetry-api` | `1.45.2` | `opentelemetry.trace` | W | W | W |
| `opentelemetry-sdk` | `1.45.2` | `opentelemetry.sdk.trace` | W | W | W |
| `opentelemetry-semantic-conventions` | `0.66b2` | `opentelemetry.semconv` | W | W | W |
| `packaging` | `26.3` | `packaging` | W | W | W |
| `playwright` | `1.62.0` | `playwright` | W | W | W |
| `pluggy` | `1.6.0` | `pluggy` | W | W | W |
| `polyfactory` | `3.3.0` | `polyfactory` | W | W | W |
| `proto-plus` | `1.29.0` | `proto` | W | W | W |
| `protobuf` | `7.36.2` | `google.protobuf` | W | W | W |
| `pyasn1` | `0.6.5` | `pyasn1` | W | W | W |
| `pyasn1-modules` | `0.4.2` | `pyasn1_modules` | W | W | W |
| `pycparser` | `3.0` | `pycparser` | W | W | W |
| `pydantic` | `2.13.5` | `pydantic` | W | W | W |
| `pydantic-core` | `2.46.5` | `pydantic_core` | S | S | S |
| `pyee` | `13.0.1` | `pyee` | W | W | W |
| `pygments` | `2.21.0` | `pygments` | W | W | W |
| `pyjwt` | `2.15.0` | `jwt` | W | W | W |
| `pytest` | `9.1.1` | `pytest` | W | W | W |
| `python-multipart` | `0.0.32` | `python_multipart` | W | W | W |
| `pywin32` | `312` | `win32api` | — | W | — |
| `pyyaml` | `6.0.3` | `yaml` | S | S | S |
| `referencing` | `0.37.0` | `referencing` | W | W | W |
| `requests` | `2.34.2` | `requests` | W | W | W |
| `rich` | `15.0.0` | `rich` | W | W | W |
| `rich-click` | `1.9.8` | `rich_click` | W | W | W |
| `rpds-py` | `2026.6.3` | `rpds` | W | W | W |
| `ruff` | `0.16.5` | `ruff` | W | W | W |
| `sniffio` | `1.3.1` | `sniffio` | W | W | W |
| `sortedcontainers` | `2.4.0` | `sortedcontainers` | W | W | W |
| `sqlalchemy` | `2.0.54` | `sqlalchemy` | W | W | W |
| `sqlparse` | `0.6.0` | `sqlparse` | W | W | W |
| `sse-starlette` | `3.4.10` | `sse_starlette` | W | W | W |
| `starlette` | `1.6.0` | `starlette` | W | W | W |
| `truststore` | `0.10.4` | `truststore` | W | W | W |
| `ty` | `0.0.77` | `ty` | W | W | W |
| `typing-extensions` | `4.16.0` | `typing_extensions` | W | W | W |
| `typing-inspection` | `0.4.4` | `typing_inspection` | W | W | W |
| `tzdata` | `2026.3` | `tzdata` | — | W | — |
| `urllib3` | `2.8.0` | `urllib3` | W | W | W |
| `uvicorn` | `0.52.4` | `uvicorn` | W | W | W |

### Conventional integration and packaging

| Workload | Linux | Windows | macOS |
| --- | --- | --- | --- |
| Full suite, including clean-room wheels and host integrations | 4,968 passed, 36 skipped | 4,968 passed, 36 skipped | 4,968 passed, 36 skipped |
| Chromium documentation conformance | 32 passed | 32 passed on retry | 32 passed |
| Built artifact inventory and installed-wheel consumers | 7 wheels and 7 sdists verified | 7 wheels and 7 sdists verified | 7 wheels and 7 sdists verified |

The full suite covers direct execution, HTTP, MCP, A2A, Events,
OpenTelemetry, the host fixtures and SQLite persistence. Transitive
dependencies inherit suite-level evidence from the exercised integrations.
The per-package probe checks import and ownership of the loaded module.
It supplies no independent behavioral assertion for every transitive
dependency. The full-suite skips include the 32 cases run in the separate
Chromium step.

The first Windows browser attempt reported one ReDoc schema fetch failure.
The [Windows retry](https://github.com/Blandskron/agnara/actions/runs/48623948801/job/149436841990)
passed all 32 browser cases on the same merge SHA. The dependency imports,
full suite and built artifacts passed on both Windows attempts.

The three build logs show `hatchling==1.33.0` and the build-isolation
wheels `packaging==26.4`, `pathspec==1.1.1`, `pluggy==1.7.0`,
`tomlkit==0.15.3` and `trove-classifiers==2026.9.21.13`. The
matrix above records the lockfile versions in the test environment.

---

### Verified free-threaded (`3.15t`) run

The [free-threaded experimental run](https://github.com/Blandskron/agnara/actions/runs/50720012079)
tested merge SHA `bebd38674f303ff386f491831041b7fbddceddfb` (branch commit
`af3d3cdfdb9e12458ae88490179562dec4b8d77b`) on 2026-12-21 with uv 0.14.0 and
final CPython 3.15.3 free-threading builds (`Py_GIL_DISABLED=1`). Each isolated
import probe ran under the interpreter's default free-threaded setting,
asserted `sys._is_gil_enabled() is False` before import, exercised deferred
native extension modules (`_cffi_backend`,
`cryptography.hazmat.bindings._rust` and `google.protobuf.descriptor`), and
recorded `sys._is_gil_enabled()` afterward. **Zero installed distributions
re-enabled the GIL on any platform.**

| Runner | Interpreter build & ABI | SQLite | `uv sync --locked` | Installed & `GIL=False` | Raw evidence |
| --- | --- | --- | --- | --- | --- |
| [Linux x86-64, glibc 2.43](https://github.com/Blandskron/agnara/actions/runs/50720012079/job/156509964697) | CPython 3.15.3t (GCC 15.2.0), `cpython-315t-x86_64-linux-gnu` | 3.46.1 | `PASS` | 83 of 83 (`0` GIL re-enabled, `0` blocked) | [Linux 3.15t artifact](https://github.com/Blandskron/agnara/actions/runs/50720012079/artifacts/17404336436) |
| [Windows Server 2025 x64](https://github.com/Blandskron/agnara/actions/runs/50720012079/job/156509964757) | CPython 3.15.3t (`v3.15.3:3c3c05e`, MSC 1952), `cp315t-win_amd64` | 3.53.4 | `BLOCKED` (`pywin32==312`) | 78 of 86 (`0` GIL re-enabled, `8` blocked) | [Windows 3.15t artifact](https://github.com/Blandskron/agnara/actions/runs/50720012079/artifacts/17404580063) |
| [macOS 26.7.3 arm64](https://github.com/Blandskron/agnara/actions/runs/50720012079/job/156509964451) | CPython 3.15.3t (`v3.15.3:3c3c05ec04b`, Clang 21.0.0), `cpython-315t-darwin` | 3.53.4 | `PASS` | 83 of 83 (`0` GIL re-enabled, `0` blocked) | [macOS 3.15t artifact](https://github.com/Blandskron/agnara/actions/runs/50720012079/artifacts/17404321850) |

On Windows x64, `uv sync --locked` stops during workspace resolution because
`pywin32==312` has no `cp315t` wheel or source distribution. When full locked
sync exits non-zero, `scripts/record_python_315_dependencies.py --mode freethreaded`
evaluates the active platform dependency graph in topological order inside a
clean `cp315t` virtual environment using exact `name==version` pins from
`uv.lock` with `--no-deps`, isolating root artifact/toolchain blockers from
their downstream dependents without relaxing `uv.lock` or installing unpinned
versions.

### Free-threaded (`3.15t`) locked dependency results

Codes in the `3.15t` table distinguish artifact provenance and failure
attribution:

- **W**: prebuilt wheel (`py3-none-*`, `cp315-cp315t-*` or `cp315-abi3t-*`)
  installed and imported with `sys._is_gil_enabled() == False`.
- **S**: source distribution built into a `cp315t` / `cp315-abi3t` wheel and
  imported with `sys._is_gil_enabled() == False`.
- **E**: workspace package installed editable and imported with
  `sys._is_gil_enabled() == False`.
- **B-ART**: upstream artifact blocker — no `cp315t`/`abi3t` wheel and no
  `sdist` published for the locked version (`pywin32==312` on Windows).
- **B-BLD**: source-build toolchain blocker — no `cp315t`/`abi3t` wheel
  published for Windows and Cargo/`rust-openssl` fails to locate an MSVC
  OpenSSL installation during `sdist` compilation (`cryptography==50.0.1` on
  Windows).
- **B-DEP**: downstream distribution blocked on Windows solely because an
  upstream dependency failed installation (`mcp` and `agnara-mcp` via
  `pywin32`; `google-auth`, `google-api-core`, `a2a-sdk` and `agnara-a2a` via
  `cryptography`).
- **—**: excluded on that OS by a PEP 508 platform marker (`colorama`,
  `pywin32` and `tzdata` on Linux and macOS; `httpx2-jsfetch` targets
  Emscripten only).

| Distribution | Version | Import | Linux 3.15t | Windows 3.15t | macOS 3.15t |
| --- | --- | --- | --- | --- | --- |
| `a2a-sdk` | `1.3.0` | `a2a` | W | B-DEP | W |
| `agnara` | `1.0.4` | `agnara` | E | E | E |
| `agnara-a2a` | `1.0.4` | `agnara_a2a` | E | B-DEP | E |
| `agnara-cli` | `1.0.4` | `agnara_cli` | E | E | E |
| `agnara-events` | `1.0.4` | `agnara_events` | E | E | E |
| `agnara-http` | `1.0.4` | `agnara_http` | E | E | E |
| `agnara-mcp` | `1.0.4` | `agnara_mcp` | E | B-DEP | E |
| `agnara-telemetry` | `1.0.4` | `agnara_telemetry` | E | E | E |
| `annotated-doc` | `0.0.5` | `annotated_doc` | W | W | W |
| `annotated-types` | `0.8.0` | `annotated_types` | W | W | W |
| `anyio` | `4.15.0` | `anyio` | W | W | W |
| `asgiref` | `3.12.1` | `asgiref` | W | W | W |
| `attrs` | `26.1.0` | `attrs` | W | W | W |
| `certifi` | `2026.10.19` | `certifi` | W | W | W |
| `cffi` | `2.1.1` | `cffi` | W | W | W |
| `charset-normalizer` | `3.5.2` | `charset_normalizer` | W | W | W |
| `click` | `8.5.0` | `click` | W | W | W |
| `colorama` | `0.4.6` | `colorama` | — | W | — |
| `cryptography` | `50.0.1` | `cryptography` | S | B-BLD | S |
| `django` | `6.1.1` | `django` | W | W | W |
| `faker` | `40.38.0` | `faker` | W | W | W |
| `fastapi` | `0.141.1` | `fastapi` | W | W | W |
| `google-api-core` | `2.43.2` | `google.api_core` | W | B-DEP | W |
| `google-auth` | `2.62.0` | `google.auth` | W | B-DEP | W |
| `googleapis-common-protos` | `1.76.0` | `google.rpc.status_pb2` | W | W | W |
| `greenlet` | `3.5.5` | `greenlet` | W | W | W |
| `h11` | `0.16.0` | `h11` | W | W | W |
| `httpcore` | `1.0.9` | `httpcore` | W | W | W |
| `httpcore2` | `2.12.0` | `httpcore2` | W | W | W |
| `httpx` | `0.28.1` | `httpx` | W | W | W |
| `httpx2` | `2.12.0` | `httpx2` | W | W | W |
| `hypothesis` | `6.168.0` | `hypothesis` | W | W | W |
| `idna` | `3.19` | `idna` | W | W | W |
| `iniconfig` | `2.3.0` | `iniconfig` | W | W | W |
| `json-rpc` | `1.15.0` | `jsonrpc` | W | W | W |
| `jsonschema` | `4.26.0` | `jsonschema` | W | W | W |
| `jsonschema-specifications` | `2025.9.1` | `jsonschema_specifications` | W | W | W |
| `litestar` | `2.24.0` | `litestar` | W | W | W |
| `litestar-htmx` | `0.5.0` | `litestar_htmx` | W | W | W |
| `markdown-it-py` | `4.2.0` | `markdown_it` | W | W | W |
| `mcp` | `2.2.0` | `mcp` | W | B-DEP | W |
| `mcp-types` | `2.2.0` | `mcp_types` | W | W | W |
| `mdurl` | `0.1.2` | `mdurl` | W | W | W |
| `msgspec` | `0.21.1` | `msgspec` | S | S | S |
| `multidict` | `6.9.1` | `multidict` | W | W | W |
| `multipart` | `2.0.0` | `multipart` | W | W | W |
| `opentelemetry-api` | `1.45.2` | `opentelemetry.trace` | W | W | W |
| `opentelemetry-sdk` | `1.45.2` | `opentelemetry.sdk.trace` | W | W | W |
| `opentelemetry-semantic-conventions` | `0.66b2` | `opentelemetry.semconv` | W | W | W |
| `packaging` | `26.3` | `packaging` | W | W | W |
| `playwright` | `1.62.0` | `playwright` | W | W | W |
| `pluggy` | `1.6.0` | `pluggy` | W | W | W |
| `polyfactory` | `3.3.0` | `polyfactory` | W | W | W |
| `proto-plus` | `1.29.0` | `proto` | W | W | W |
| `protobuf` | `7.36.2` | `google.protobuf` | W | W | W |
| `pyasn1` | `0.6.5` | `pyasn1` | W | W | W |
| `pyasn1-modules` | `0.4.2` | `pyasn1_modules` | W | W | W |
| `pycparser` | `3.0` | `pycparser` | W | W | W |
| `pydantic` | `2.13.5` | `pydantic` | W | W | W |
| `pydantic-core` | `2.46.5` | `pydantic_core` | S | S | S |
| `pyee` | `13.0.1` | `pyee` | W | W | W |
| `pygments` | `2.21.0` | `pygments` | W | W | W |
| `pyjwt` | `2.15.0` | `jwt` | W | W | W |
| `pytest` | `9.1.1` | `pytest` | W | W | W |
| `python-multipart` | `0.0.32` | `python_multipart` | W | W | W |
| `pywin32` | `312` | `win32api` | — | B-ART | — |
| `pyyaml` | `6.0.3` | `yaml` | S | S | S |
| `referencing` | `0.37.0` | `referencing` | W | W | W |
| `requests` | `2.34.2` | `requests` | W | W | W |
| `rich` | `15.0.0` | `rich` | W | W | W |
| `rich-click` | `1.9.8` | `rich_click` | W | W | W |
| `rpds-py` | `2026.6.3` | `rpds` | W | W | W |
| `ruff` | `0.16.5` | `ruff` | W | W | W |
| `sniffio` | `1.3.1` | `sniffio` | W | W | W |
| `sortedcontainers` | `2.4.0` | `sortedcontainers` | W | W | W |
| `sqlalchemy` | `2.0.54` | `sqlalchemy` | W | W | W |
| `sqlparse` | `0.6.0` | `sqlparse` | W | W | W |
| `sse-starlette` | `3.4.10` | `sse_starlette` | W | W | W |
| `starlette` | `1.6.0` | `starlette` | W | W | W |
| `truststore` | `0.10.4` | `truststore` | W | W | W |
| `ty` | `0.0.77` | `ty` | W | W | W |
| `typing-extensions` | `4.16.0` | `typing_extensions` | W | W | W |
| `typing-inspection` | `0.4.4` | `typing_inspection` | W | W | W |
| `tzdata` | `2026.3` | `tzdata` | — | W | — |
| `urllib3` | `2.8.0` | `urllib3` | W | W | W |
| `uvicorn` | `0.52.4` | `uvicorn` | W | W | W |

#### Free-threaded native wheel and source-build details

- **Prebuilt `cp315t` / `cp315-abi3t` wheels**: `cffi==2.1.1`,
  `charset-normalizer==3.5.2`, `greenlet==3.5.5`, `multidict==6.9.1` and
  `rpds-py==2026.6.3` resolved native `cp315t` wheels on all three OSes;
  `hypothesis==6.168.0` resolved `cp315-abi3t` wheels (`hypothesis._native`).
  All kept `sys._is_gil_enabled() == False`.
- **Pure-Python fallback wheels (`py3-none-any`)**: `sqlalchemy==2.0.54` and
  `protobuf==7.36.2` lack `cp315t`/`abi3t` wheels in `uv.lock` and resolved to
  their `py3-none-any` wheels on all three OSes. SQLite persistence integration
  tests passed across all three OSes; the `protobuf` pure-Python behavioral
  divergence in `agnara-a2a` is detailed below.
- **Source builds (`S`)**:
  - `pydantic-core==2.46.5` built `cp315-cp315t` wheels from source via
    `maturin`/Rust on Linux, Windows (with the runner's MSVC linker present,
    resolving the local toolchain blocker noted in `#839`) and macOS.
  - `msgspec==0.21.1` built `cp315-cp315t` C extension wheels from source on
    Linux, Windows and macOS.
  - `pyyaml==6.0.3` built `cp315-cp315t` wheels from source on all three OSes
    (`yaml.__with_libyaml__ == True` on Linux; pure-Python fallback
    `yaml.__with_libyaml__ == False` on Windows and macOS where C `libyaml`
    headers were absent from the build isolation environment).
  - `cryptography==50.0.1` built `cp315-abi3t` wheels from source on Linux and
    macOS and passed `cryptography.hazmat.bindings._rust` with the GIL
    disabled.

#### Upstream blockers and integration findings under `-X gil=0`

| Workload (`python -X gil=0`) | Linux 3.15t | Windows 3.15t | macOS 3.15t |
| --- | --- | --- | --- |
| Isolated Core wheel suite (`freethreaded-core`, `-X gil=0`) | 1,222 passed (`0` failed) | 1,222 passed (`0` failed) | 1,222 passed (`0` failed) |
| Ecosystem pytest suite (`freethreaded-ecosystem`, `-X gil=0`) | 4,980 passed, 36 skipped (`0` failed) | 2,752 passed, 32 skipped (`0` failed across installed layers; MCP & A2A blocked before collection) | 4,980 passed, 36 skipped (`0` failed) |
| Chromium documentation conformance (`-X gil=0`) | 32 passed | 32 passed | 32 passed |
| Built artifact inventory (`hatchling==1.33.0`) | 7 wheels and 7 sdists built and verified | 7 wheels and 7 sdists built (`check_distributions.py` skipped while `agnara-mcp` is blocked) | 7 wheels and 7 sdists built and verified |

1. **Windows `pywin32==312` missing `cp315t` artifact ([mhammond/pywin32](https://github.com/mhammond/pywin32))**:
   `mcp==2.2.0` requires `pywin32>=311` on `sys_platform == 'win32'`.
   `pywin32==312` publishes conventional wheels through `cp315` with no
   `cp315t` wheel and no `sdist`, blocking `pywin32`, `mcp` and `agnara-mcp`
   on Windows `3.15t`. Linux and macOS exclude `pywin32` and pass the full
   `tests/mcp/` and clean-room MCP consumer suites under `-X gil=0`.
2. **Windows `cryptography==50.0.1` missing `cp315t`/`abi3t` wheel ([pyca/cryptography](https://github.com/pyca/cryptography))**:
   `cryptography==50.0.1` publishes `cp311-abi3` and `cp314-cp314t` wheels on
   PyPI, so `cp315t` falls back to `sdist`. On Windows MSVC without a
   preconfigured OpenSSL directory for Cargo (`rust-openssl`), `maturin` fails
   in `openssl-sys`, transitively blocking `google-auth==2.62.0`,
   `google-api-core==2.43.2`, `a2a-sdk==1.3.0` and `agnara-a2a==1.0.4` on
   Windows `3.15t`. Note that `pydantic-core==2.46.5` and `pydantic==2.13.5`
   themselves build and pass `tests/experiments/test_pydantic_schema_adapter.py`
   and `tests/integration/fastapi` on Windows `3.15t` under `-X gil=0`.
3. **`protobuf==7.36.2` pure-Python wheel fallback in `agnara-a2a` (resolved by [#851](https://github.com/Blandskron/agnara/issues/851) / [PR #853](https://github.com/Blandskron/agnara/pull/853), upstream [protocolbuffers/protobuf](https://github.com/protocolbuffers/protobuf))**:
   During initial `3.15t` probing ([run 50720012079](https://github.com/Blandskron/agnara/actions/runs/50720012079)),
   `protobuf==7.36.2` resolved to `protobuf-7.36.2-py3-none-any.whl` instead of
   `cp310-abi3` (`upb`), exposing that `upb` rather than `agnara-a2a` had been
   enforcing ADR 0098's 31-level output nesting ceiling. Following PR #853,
   `agnara-a2a` enforces both the 47-input and 31-output ceilings explicitly,
   and all 4,980 tests pass (`0` failed) on Linux and macOS `3.15t` in
   [run 51058504626](https://github.com/Blandskron/agnara/actions/runs/51058504626)
   (see [`docs/research/python-315-validation.md#free-threaded`](python-315-validation.md#free-threaded)).
4. **`NOT RUN` boundaries**:
   `pip` and `Granian` are not selected by the workspace lock or test
   workloads (`NOT RUN` in both conventional and `3.15t` matrices). Windows
   `3.15t` behavioral execution for `mcp`/`agnara-mcp` and `a2a-sdk`/`agnara-a2a`
   remains `NOT RUN` (blocked before collection by `pywin32==312` and
   `cryptography==50.0.1` respectively).

## Compatibility

P315-01

[Issue #840](https://github.com/Blandskron/agnara/issues/840) tracks the
validation specified in the [Python 3.15 plan](https://github.com/Blandskron/agnara/blob/v1.1.0/ROADMAP.md#python-315-readiness). The
required CI and release baseline remains CPython 3.14.

The [validation workflow](../../.github/workflows/python-315-validation.yml)
runs on Linux, Windows and macOS for pull requests to `develop` or `main` that change the
workflow, packages, tests, dependency inputs or validation reports. Each job
provisions CPython 3.15.3 final, verifies the conventional interpreter,
syncs the workspace from `uv.lock` and records the tested source commit,
operating system, interpreter and installed dependency evidence.

The full pytest run includes the architecture and integration suites.
The installed-artifact fixtures build wheels and create a fresh environment
with the interpreter running pytest. They verify installed imports and
exercise the reference consumers, including the Starlette and FastAPI
host integrations. The workflow also checks the built wheel and source
distribution inventory and runs the explicit Chromium conformance suite.

Record platform results, skips and failures with links to the exact runs in
[#840](https://github.com/Blandskron/agnara/issues/840). Earlier
[Linux evidence](https://github.com/Blandskron/agnara/issues/840#issuecomment-7593673626)
compares the ordinary pytest suite under 3.14.4 and 3.15.3. Dependency artifact availability, source-build paths and the separate
free-threaded `3.15t` cells are tracked in the
[dependency matrix](python-315-validation.md#dependencies). The support
declaration (P315-12) follows the [support gate](../../QUALITY_GATES.md#python-support-gate).

## Concurrency

P315-03

Issue [#841](https://github.com/Blandskron/agnara/issues/841) audits the
[Python 3.15 readiness plan](https://github.com/Blandskron/agnara/blob/v1.1.0/ROADMAP.md#python-315-readiness) at source commit
[`b774752`](https://github.com/Blandskron/agnara/tree/b774752d587e02f6e03473ed5d138b78792ef24f).
The audit records confinement, synchronization and test coverage for state
owned by Agnara. Platform and third-party compatibility belong to P315-02
and P315-11.

### State ownership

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

### Execution evidence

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

#### Bounded store stress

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

### Disposition

The audited code uses lock-protected transitions, publication of read-only
indexes, and explicit event-loop or invocation ownership. Preserve those
boundaries when adding host integrations. Full free-threaded compatibility
requires P315-02 platform and SDK runs, plus P315-11 evidence for dependency
imports and their GIL behavior.

## Free-threaded

P315-02

[#854](https://github.com/Blandskron/agnara/issues/854) tracks the independent
free-threaded CPython 3.15t validation specified in the
[Python 3.15 readiness plan](https://github.com/Blandskron/agnara/blob/v1.1.0/ROADMAP.md#p315-02--cpython-315-free-threaded).
It builds on the [P315-03 concurrency ownership audit](python-315-validation.md#concurrency)
([#841](https://github.com/Blandskron/agnara/issues/841)), the
[P315-11 dependency matrix](python-315-validation.md#dependencies)
([#839](https://github.com/Blandskron/agnara/issues/839)) and the
backend-independent A2A nesting ceiling fix
([#851](https://github.com/Blandskron/agnara/issues/851),
[PR #853](https://github.com/Blandskron/agnara/pull/853)).

CPython 3.15t remains [experimental](../MATURITY.md). Conventional CPython
3.15 support does not extend to free-threaded builds.

### Lane separation and GIL invariants

The [validation workflow](../../.github/workflows/python-315-validation.yml)
runs two independent free-threaded lanes alongside the conventional
[P315-01 lane](python-315-validation.md#compatibility) across Linux x86-64, Windows x64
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

### Verified cross-platform run

[Run 51058504626](https://github.com/Blandskron/agnara/actions/runs/51058504626)
tested branch commit `c878688a0c103487987e7bfdfca3fa8e89b3255c` (merged into
`develop` as `62d7a7e`; PR test merge commit `4f6c514`) on 2026-12-22 with
`uv 0.14.0` and final CPython 3.15.3 free-threading builds (`Py_GIL_DISABLED=1`).
All nine jobs in the workflow — three conventional `3.15.3`, three
`3.15.3t Core` and three `3.15.3t Ecosystem` — completed green (`rc=0`).

#### 1. Core lane (`agnara` stdlib-only kernel)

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

#### 2. Ecosystem / adapters lane

| Runner | Installed & `GIL=False` | Pytest ecosystem suite (`-X gil=0`) | Chromium UI / Explorer (`-X gil=0`) | Packaging (`hatchling==1.33.0`) | Raw evidence |
| --- | --- | --- | --- | --- | --- |
| [Linux x86-64, glibc 2.43](https://github.com/Blandskron/agnara/actions/runs/51058504626/job/157648436508) | 83 of 83 (`0` GIL re-enabled) | **4,980 passed, 36 skipped** in 125.12 s (`0` failed) | **32 passed** in 25.44 s | 7 wheels and 7 sdists built and verified | [Linux Ecosystem artifact](https://github.com/Blandskron/agnara/actions/runs/51058504626/artifacts/17548015302) |
| [Windows Server 2025 x64](https://github.com/Blandskron/agnara/actions/runs/51058504626/job/157648436472) | 78 of 86 (`0` GIL re-enabled, `8` blocked) | **2,752 passed, 32 skipped** in 60.26 s (`0` failed across installed layers) | **32 passed** in 27.45 s | 7 wheels and 7 sdists built | [Windows Ecosystem artifact](https://github.com/Blandskron/agnara/actions/runs/51058504626/artifacts/17547297899) |
| [macOS 26.7.3 arm64](https://github.com/Blandskron/agnara/actions/runs/51058504626/job/157648436574) | 83 of 83 (`0` GIL re-enabled) | **4,980 passed, 36 skipped** in 192.06 s (`0` failed) | **32 passed** in 30.92 s | 7 wheels and 7 sdists built and verified | [macOS Ecosystem artifact](https://github.com/Blandskron/agnara/actions/runs/51058504626/artifacts/17548540379) |

#### Per-surface ecosystem matrix (`3.15.3t`, `-X gil=0`)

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

### Free-threaded limitations

- Lifecycle confinement remains unchanged: one `DIContainer` and
  `CapabilityRuntime` belong to one owning event loop (`P315-03`); cross-thread
  sharing applies to immutable compiled registries/plans and thread-synchronized
  stores such as `InMemoryIdempotencyStore`.
- Windows `3.15t` support for `agnara-mcp` and `agnara-a2a` remains blocked on
  upstream `cp315t`/`abi3t` wheels for `pywin32` and `cryptography`.
- See the [P315-12 conventional review](../../PERFORMANCE.md#python-315-support-review)
  for the same-commit matrix and the separate free-threaded scope.
