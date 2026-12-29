# Validation in real applications

These are proposed contracts for PORT-00, FIELD-01, PORT-01 and EVT-01 in the
[roadmap](../../../ROADMAP.md). Public repository evidence is distinguished
from the proposed tests below. No live deployment or customer data was used.
Use synthetic records and local substitutes first. Require a willing host,
a named operator and reproducible evidence before counting a field result.

## First consumer to revalidate

[KronMCP's engine](https://github.com/Blandskron/KronMCP/blob/fd1764f60f85485c5f6ef90b2cffc78b1d5d5015/engine/engine.py#L145-L177)
already compiles Agnara execution plans with a custom schema adapter.
Its [architecture notes](https://github.com/Blandskron/KronMCP/blob/fd1764f60f85485c5f6ef90b2cffc78b1d5d5015/docs/arquitectura.md#lo-que-falta-en-agnara)
explain why the gateway owns the MCP client, SDK, changing tool list and
remote schema handling. This is evidence for a replaceable kernel boundary.

The [consumer manifest](https://github.com/Blandskron/KronMCP/blob/fd1764f60f85485c5f6ef90b2cffc78b1d5d5015/pyproject.toml)
selects Python 3.14, `agnara>=1.0.4,<1.1` and `mcp>=2.4.1,<2.5`.
Read the consumer and adapter dependencies with `tomllib`, parse each with
`packaging.requirements.Requirement` and test each exact pin against the
consumer specifier. The audit performed this check for all three revisions.

| Agnara adapter manifest | Core pin admitted | SDK pin admitted |
| --- | --- | --- |
| [Published source](https://github.com/Blandskron/agnara/blob/v1.0.4/packages/agnara-mcp/pyproject.toml) | 1.0.4 yes | 2.2.0 no |
| [Development](https://github.com/Blandskron/agnara/blob/f002a774f37e230e2d7df02056b5479755322006/packages/agnara-mcp/pyproject.toml) | 1.0.4 yes | 2.2.0 no |
| [Candidate](https://github.com/Blandskron/agnara/blob/7c948a6fa80c044c59eb499beca6801ca7e55640/packages/agnara-mcp/pyproject.toml) | 1.1.0 no | 2.2.0 no |

The gateway uses core directly, so the SDK conflict applies only if someone
adds the packaged MCP adapter. Its core range already prevents automatic
adoption of 1.1.0. This is dependency resolution evidence. It says nothing
about behavioral incompatibility. Rehearse core alone in a disposable consumer
with a deliberately changed local version constraint. Test replacement of a
catalogue while a call is active, scope withdrawal, remote schema validation
and resource closure. Keep SDK upgrades separate. Never widen either project's
pins on the strength of this comparison.

## Other public evidence

Read on 29 December 2026. These are the respective projects' descriptions,
without independent deployment validation.

| Project | Implication for the trial |
| --- | --- |
| [KronIAM](https://github.com/Blandskron/KronIAM/blob/ac3271d52b9c5fefce553b0477ff82d8d0b35502/README.md) | A Django service owns users and organizations. Keep organizational membership verification upstream. |
| [KronLLM](https://github.com/Blandskron/KronLLM/blob/da68177658fb7c7be0fcb266ccf2419f42b69334/README.md) | Its guide describes simulated provider coverage. Separate compatibility with that fixture from real model execution. |
| [KronRAG](https://github.com/Blandskron/KronRAG/blob/867d45f4ab0080326e17031b7e2ea8ac283cf00d/README.md) | Use the citation-bearing retrieval API. The guide places MCP and OCR outside current functionality. |
| [KronRegistry](https://github.com/Blandskron/KronRegistry/blob/5251fa2508e0b17dfe9b729dcd394c04b11ed513/README.md) | The static component catalogue and read-only MCP server can describe distribution compatibility. Keep live per-principal visibility in the application. |
| [KronDocs](https://github.com/Blandskron/KronDocs/blob/ad5688bc24c040692138bc059a64700b7f50153e/README.md) | Document approvals and audit provide a concrete test of binding an approval to the reviewed revision. |
| [KronFlow](https://github.com/Blandskron/KronFlow/blob/dc117dd102d3410f11f9b72a2b218c17fa60983f/README.md) | Keep outbox, consent and conversation ownership in the host. Reconcile effects after restart. |
| [KronLearn](https://github.com/Blandskron/KronLearn/blob/2d034e1de3d09981268c47e814a0066d104ccd6f/README.md) | Existing FastAPI services and KronIAM favor a single embedded service trial before wider rollout. |
| [KronCode](https://github.com/Blandskron/KronCode/blob/a6f1a662db3e484ee17c0dfed3aa3c358f4005da/README.md) | The local assistant has per-step approvals and supports Python versions below 3.14. Test process isolation for older installations. |
| KronAstro | No matching public repository was found under the owner at review time. Treat the scenario below as a proposed workload only. |

## One operation through different hosts

Start with an application-owned document review. A typed capability accepts
a document reference and revision and returns a typed review receipt. The
application resolves the reference inside the verified tenant, records a
single effect under a scoped operation key and exposes only safe result
fields. OCR, storage, model routing and policy evidence are explicit ports.
Keep raw documents, credentials and prompts outside discovery and telemetry.

1. Reproduce the [shared calculator](../../../examples/http_mcp.py) from
   installed artifacts. Replace only the domain and provider bindings with
   the review service. Run the same fixture directly, through HTTP and via an
   official MCP client. Configure identity independently at each trusted edge.
2. Give two viewers different rights to the same synthetic document ID.
   List operations, revoke access, repeat the old call and change an approved
   argument. Count provider entries, handler calls, committed writes, cleanup,
   response categories and traces. Require zero denied business effects,
   no cross-tenant payloads, one receipt for each accepted operation and
   cleanup of every acquired resource. Compare wire semantics separately.
3. Move the same business service behind an independent ASGI host. Repeat
   after a wheel upgrade, then roll back to the previous compatible adapter
   set. Preserve database compatibility. Stop intake and reconcile pending
   effects before retrying ambiguous operations.
4. For the event variant add a separate inbound binding. Interrupt before
   commit, after commit and while settling. Check the durable record from
   another process. Exercise redelivery and poison-message quarantine. A
   volatile invocation cache cannot stand in for this check.

## Candidate collaborators and controls

| Scenario and owner | Boundary to validate | Independent control and observable failure |
| --- | --- | --- |
| Enterprise identity · KronIAM | Host maps verified actor, subject and tenant to the plan. The API checks resource ownership. | Local identity fixture plus independent OIDC issuer. Rotate authority between discovery and invocation. Count stale grants. |
| Model access · KronLLM | A provider port selects models and owns cost, timeout and retry policy. | Deterministic fake model then a separately authorized provider. Swap backends without editing capability code. Record spend and model latency separately. |
| Retrieval · KronRAG | A tenant-scoped repository returns untrusted excerpts and source IDs. | Local corpus with overlapping IDs and misleading tool suggestions. No unauthorized retrieval or induced writes. |
| Tools · KronMCP | Client/server host owns discovery, transport lifetime and tool allowlist. | Official SDK in-process control then independent network consumer. Verify filtered names, schema parity, revocation and client close. |
| Service discovery · KronRegistry | Publish filtered, versioned snapshots with expiry and provenance. | File-based catalogue with the same contract. Replace an old snapshot and verify stale metadata cannot authorize an action. |
| Documents · KronDocs | Bounded input, isolated extraction worker, typed receipt and durable storage. | Local text service behind Starlette. Reject oversized input, propagate cancellation and verify cleanup and deduplication. |
| Automation · KronFlow | Conversation engine persists a pending approval outside core. | External worker and SQLite ledger. Restart between approval and submission. Reauthorize on resume and count committed effects. |
| Education · KronLearn | Separate tutor, assessor and learner roles. | Independent classroom API with synthetic records. Cross-course requests must neither list private tools nor receive grades. |
| Scientific multiagent work · KronAstro | Coordinator fans out bounded analysis over immutable dataset references. | Local process workers with seeded inputs. Compare result tolerance, lineage, partial failure, cancelled work and memory. |
| Engineering tools · KronCode | Narrow read-only repository capabilities and separately approved writes. | Disposable project and local CLI client. Review a proposed change, alter its target, require new consent and verify no unintended writes. |

## Independent evidence and decision

Use the existing [Django](../../../examples/django_embedding.py),
[FastAPI](../../../examples/fastapi_embedding.py),
[Starlette](../../../examples/starlette_embedding.py) and
[Litestar](../../../examples/litestar_embedding.py) hosts for conventional
API and enterprise integration. The [SQLite example](../../../examples/sqlite_persistence.py)
and [event consumer](../../../examples/events_inbound.py) supply local controls
for distributed failure scenarios. Their [tested limits](../../INTEROPERABILITY.md)
remain in force. External teams should be able to install without any Kron
package, environment variable or network endpoint.

For each run retain a redacted record of commit, wheel hashes, host and
protocol versions, lockfile, OS, workload seed, synthetic tenant, approval
state, outcome, number of effects, resource counts, latency distribution,
retry owner and final settlement. Separate network, broker, model and runtime
time. Record developer setup time, changes to application code and any
unrecoverable manual step. Reproduce independently on a second host. A
passing stub is a fixture result. Only a host-owned run with operator review
qualifies as field evidence. Record unsupported cases and decline an adapter
if a host recipe already preserves the contract.
