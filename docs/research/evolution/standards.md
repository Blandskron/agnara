# Standards and interoperability · 29 December 2026

Protocol revisions, wire values and SDK releases have different lifetimes.
The [lock](../../../uv.lock) and [fixtures](../../INTEROPERABILITY.md) identify
tested versions. Primary sources below record the upstream snapshot.
Proposed checks carry no conformance claim.

| Primary specification | Implemented boundary and experiment |
| --- | --- |
| [MCP 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28) | [Tool profile](../../MCP_CONFORMANCE.md) pins SDK and types 2.2.0. Compare [SDK 2.4.1](https://pypi.org/project/mcp/2.4.1/) on revision, filtered lists, schemas, auth errors and close over a real session. Do not advertise Tasks or resumable interactions. |
| [A2A latest release](https://github.com/a2aproject/A2A/releases/latest), 1.0 patch 1 | [JSON-RPC profile](../../A2A_SERVICE.md) uses protocol 1.0 with SDK fixture 1.3.0. Compare [SDK 1.4.1](https://pypi.org/project/a2a-sdk/1.4.1/) on single-message, deadline, disconnect and unsupported methods. |
| [OpenAPI 3.2.1](https://spec.openapis.org/oas/v3.2.1.html) | [Emitter](../../../packages/agnara-http/src/agnara_http/_openapi.py) targets 3.2.0. Diff documents, visibility, schema fixtures and renderer behavior before changing the pin. Omit unrepresentable streams. |
| [CloudEvents 1.0 patch 2](https://github.com/cloudevents/spec/releases/latest) and [AsyncAPI 3.1.0](https://www.asyncapi.com/docs/reference/specification/v3.1.0) | [Inbound structured JSON](../../EVENTS_INBOUND.md) uses wire specversion 1.0. Test event type, integer fidelity, settlement, redelivery and detached projection. The broker stays external. |
| [JSON Schema 2020-12](https://json-schema.org/specification) | Event projection uses Draft-07. Preserve explicit dialects. Reject unrepresentable constraints at compilation. Compare valid and invalid instances against runtime and declared dialect. |
| [OpenTelemetry specification 1.64.0](https://opentelemetry.io/docs/specs/otel/) | [Bridge](../../TELEMETRY.md) uses Python API 1.45.2 in the lock. Compare [API 1.46.2](https://pypi.org/project/opentelemetry-api/1.46.2/) with and without a collector. Bound labels, check child spans and exporter shutdown. |
| [OAuth 2.0](https://www.rfc-editor.org/rfc/rfc6749.html), [security BCP](https://www.rfc-editor.org/rfc/rfc9700.html), [OIDC Core 1.0 errata 2](https://openid.net/specs/openid-connect-core-1_0.html) | A trusted host verifies issuer, token purpose, audience and expiry. Separate ID tokens from API authorization. Use PKCE for public authorization-code clients. Test wrong audience and revoked access. [Token exchange](https://www.rfc-editor.org/rfc/rfc8693.html) informs [delegation research](../../rfc/0005-protocol-neutral-delegation.md). Nesting grants no delegation. |

Run locked control and isolated candidate consumers against the same application,
interpreter and fixtures. An incompatible exact pin is a result. Use a
disposable reviewed pin change for further evaluation. Compare outcomes and
side-effect counts, then verify wire documents, errors, cache controls and
shutdown separately. Store commit, lock hashes, negotiated revision, platform
and exclusions. Stop promotion on any unexplained authorization, disclosure
or lifecycle difference. Restore the reviewed adapter set.

## Interpreter boundary

[3.14.11](https://docs.python.org/3.14/whatsnew/3.14.html) and
[3.15.3](https://docs.python.org/3.15/whatsnew/3.15.html) are upstream
documentation snapshots. Keep the 3.14 floor and both conventional CI lines.
Specialization changes warm behavior. Compare the experimental JIT on/off
on the same build. Lazy imports can move cost and exceptions to first use.
Measure import, first compile and first response together. A 3.15-only
mapping or sentinel needs a measured gain and a 3.14 route.

Use [TaskGroup and timeouts](https://docs.python.org/3.15/library/asyncio-task.html)
for owned I/O and propagate cancellation after cleanup. Compare CPU-bound
processes and [free-threaded workers](https://docs.python.org/3.15/howto/free-threading-python.html)
with matching inputs, affinity and GIL state checked after imports. Record
RSS, allocation peaks, [GC counts](https://docs.python.org/3.15/library/gc.html)
and retained objects across shutdown cycles. RSS alone cannot identify a
Python leak. ABI compatibility cannot guarantee extension safety.
Separate [platform evidence](../python-315-validation.md) from
[performance](performance.md).
