# P315-11 CPython 3.15 and 3.15t dependency matrix

The [compatibility workflow](../../.github/workflows/python-315-validation.yml)
evaluates the locked workspace across Linux, Windows and macOS in separate
conventional (`3.15.3`) and free-threaded (`3.15.3t`) lanes. It records the
interpreter, platform and ABI, installer output, wheel tags, GIL state before
and after import, and integration and packaging results for the same checkout.

[#839](https://github.com/Blandskron/agnara/issues/839) tracks this matrix under
the [readiness plan](python-315-readiness.md#p315-11--dependency-compatibility-matrix).
Codex collected the conventional `3.15.3` cells that feed the
[conventional validation](python-315-compatibility.md); `gemini-cli` collected
the separate free-threaded `3.15.3t` cells that feed the
[P315-02 free-threaded validation](python-315-free-threaded.md) and the
[concurrency audit](python-315-concurrency.md). Python `>=3.14` remains the
required CI and release baseline; these results are research evidence, not an
official Python 3.15 or free-threading support declaration.

## Verified conventional run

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

## Conventional locked dependency results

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

## Conventional integration and packaging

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

## Verified free-threaded (`3.15t`) run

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

## Free-threaded (`3.15t`) locked dependency results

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

### Free-threaded native wheel and source-build details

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

### Upstream blockers and integration findings under `-X gil=0`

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
   (see [`python-315-free-threaded.md`](python-315-free-threaded.md)).
4. **`NOT RUN` boundaries**:
   `pip` and `Granian` are not selected by the workspace lock or test
   workloads (`NOT RUN` in both conventional and `3.15t` matrices). Windows
   `3.15t` behavioral execution for `mcp`/`agnara-mcp` and `a2a-sdk`/`agnara-a2a`
   remains `NOT RUN` (blocked before collection by `pywin32==312` and
   `cryptography==50.0.1` respectively).
