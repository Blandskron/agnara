# P315-01 conventional CPython 3.15 validation

[Issue #840](https://github.com/Blandskron/agnara/issues/840) tracks the
validation specified in the [Python 3.15 plan](python-315-readiness.md). The
required CI and release baseline remains CPython 3.14.

The [experimental workflow](../../.github/workflows/python-315-validation.yml)
runs on Linux, Windows and macOS for pull requests to `develop` that change the
validation workflow, reports or installed-artifact fixtures. Each job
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
[dependency matrix](python-315-dependencies.md). The support
declaration has its own P315-12 review criteria.
