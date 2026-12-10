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

Free-threaded cells are separate. The
[concurrency audit](python-315-concurrency.md) records the narrower 3.15t
coverage, including the Windows MCP wheel and A2A toolchain blockers.
