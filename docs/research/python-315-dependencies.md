# P315-11 conventional CPython 3.15 dependency matrix

The [compatibility workflow](../../.github/workflows/python-315-validation.yml)
repeats the locked workspace install on Linux, Windows and macOS. It records
the interpreter, platform and ABI, installer output, wheel tags and import
results for each installed distribution. The suite and build steps show
integration and packaging results for the same checkout.

Codex owns the evidence collection for [#839](https://github.com/Blandskron/agnara/issues/839).
The [readiness plan](python-315-readiness.md#p315-11--dependency-compatibility-matrix)
governs the evidence. Results from this matrix feed the
[conventional validation](python-315-compatibility.md).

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

## Locked dependency results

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

## Integration and packaging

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
**NOT RUN:** pip and Granian, which this workload does not select, and the
remaining free-threaded cells. The
[concurrency audit](python-315-concurrency.md) links the separately observed
Windows MCP wheel and A2A toolchain blockers.
