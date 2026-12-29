# Strategic evidence, December 2026

This is the evidence behind the [roadmap](../../../ROADMAP.md): what was
measured, what it supports and what it cannot prove. It condenses two reviews.

- The strategic audit in [#903](https://github.com/Blandskron/agnara/issues/903),
  run on [develop f002a77](https://github.com/Blandskron/agnara/tree/f002a774f37e230e2d7df02056b5479755322006).
  Its full reports stay available at the 1.1.0 tag:
  [overview](https://github.com/Blandskron/agnara/blob/v1.1.0/docs/research/evolution/README.md),
  [ecosystem](https://github.com/Blandskron/agnara/blob/v1.1.0/docs/research/evolution/ecosystem.md),
  [agents](https://github.com/Blandskron/agnara/blob/v1.1.0/docs/research/evolution/agents.md),
  [field](https://github.com/Blandskron/agnara/blob/v1.1.0/docs/research/evolution/field.md),
  [performance](https://github.com/Blandskron/agnara/blob/v1.1.0/docs/research/evolution/performance.md) and
  [standards](https://github.com/Blandskron/agnara/blob/v1.1.0/docs/research/evolution/standards.md).
- The code and documentation audit in
  [#914](https://github.com/Blandskron/agnara/issues/914), run on the 1.1.0
  source after publication.

[Agent measurements](agent-measurements.json) and
[runtime measurements](measurements.json) are frozen records. Both reviews ran
on Windows x64 with conventional CPython 3.14.4 on a shared workstation. They
certify neither another platform nor a deployment.

## What the evidence supports

| Decision | Evidence |
| --- | --- |
| Keep the kernel. Do not add an orchestration layer. | [One rule, three entry points](#one-rule-three-entry-points) and the [comparison](#where-agnara-competes). |
| Repair the 1.1.0 contracts before adding surfaces. | [Code audit](#code-audit-of-110). |
| Compete on semantics that hold after discovery, not on "one function, two protocols". | [Comparison](#where-agnara-competes). |
| Give agents smaller, version-bound reading paths. | [Agents as consumers](#agents-as-consumers). |
| Leave budgets and the registry alone until a stable host confirms a regression. | [Performance](#performance). |
| Keep identity, orchestration, brokers and durable recovery with the host. | [Threat model](../../THREAT_MODEL.md), ADR 0102 and the [field contract](#field-consumers). |

## One rule, three entry points

[The parity experiment](../../../tests/research/test_policy_parity.py) keeps
one capability, ASGI lifespan, in-process MCP client and set of plans alive. It
lists the tool once and then changes one application rule without refreshing
the list. All 12 calls passed their assertions.

| Rule and input | Direct | HTTP | MCP | Resource opens / handler entries / closes |
| --- | --- | --- | --- | --- |
| Available, valid | Success 7 | 200 | Result 7 | 3 / 3 / 3 |
| Available, wrong type | Invalid input | 400 | Invalid input | 0 / 0 / 0 |
| Unavailable, valid | Forbidden | 403 | Forbidden | 0 / 0 / 0 |
| Unavailable, wrong type | Forbidden | 403 | Forbidden | 0 / 0 / 0 |

Each request evaluated the rule once and only the three successes acquired a
resource. This is a mutable business decision on one event loop. It tests no
remote identity provider, token revocation, network transport or competing
stack. The custom policy object needs explicit `CapabilityDefinition`
registration, because the decorator has no `policies` argument.

## Code audit of 1.1.0

The review read the source of the seven distributions, the repository scripts,
the workflows and every Markdown file. A finding was filed only after an
executable reproduction against the 1.1.0 source. The baseline suite passed
5,023 tests with 38 skips, so each of these is a gap the suite did not cover.

| Issue | Contract that does not hold |
| --- | --- |
| [#915](https://github.com/Blandskron/agnara/issues/915) | An explicit `Success` from a handler, or a codec failure after the effect, breaks direct idempotency. |
| [#916](https://github.com/Blandskron/agnara/issues/916) | A dataclass is constructed before its fields are validated, and some errors echo the submitted value. |
| [#917](https://github.com/Blandskron/agnara/issues/917) | Closing a container is not final, and ambiguous dependency declarations are accepted. |
| [#918](https://github.com/Blandskron/agnara/issues/918) | `Principal` accepts invalid identities, and a retained `CapabilityInvoker` outlives its invocation. |
| [#919](https://github.com/Blandskron/agnara/issues/919) | Adapters compile capability shapes they can never serve. |
| [#920](https://github.com/Blandskron/agnara/issues/920) | A withheld safety field is published as its low-risk default. |
| [#921](https://github.com/Blandskron/agnara/issues/921) | The event consumer grows without bound, can drop a delivery at shutdown and refuses legal media type parameters. |
| [#922](https://github.com/Blandskron/agnara/issues/922) | The CLI accepts names its generated files cannot represent. |
| [#923](https://github.com/Blandskron/agnara/issues/923) | Release build inputs are not pinned, and dependencies are audited only at release time. |
| [#924](https://github.com/Blandskron/agnara/issues/924) | Streaming outcomes are counted as `unknown`, and MCP and A2A output failures leave no operator log. |
| [#925](https://github.com/Blandskron/agnara/issues/925) | Numeric, length and origin decoding accept or miss forms they should not. |
| [#926](https://github.com/Blandskron/agnara/issues/926) | A deeply nested A2A message is not answered as invalid input. |
| [#927](https://github.com/Blandskron/agnara/issues/927) | `scripts/agent.py` ignores declared blockers, priority and lease ownership. |

Missing features are items of the [roadmap](../../../ROADMAP.md), not findings.
Suspected vulnerabilities follow the private process in
[SECURITY.md](../../../SECURITY.md) and are never listed here.

The documentation review found four guides for the same embedding bridge, two
MCP references, a roadmap and a backlog with the same items, proposed CLI
commands mixed with installed ones and several statements that 1.1.0 or the
adapters were unpublished. [#914](https://github.com/Blandskron/agnara/issues/914)
unifies them.

## Where Agnara competes

FastAPI [added MCP in 0.169.0](https://github.com/fastapi/fastapi/pull/17036)
on 27 December 2026, and its [guide](https://fastapi.tiangolo.com/tutorial/mcp/)
shows one function exposed twice. A shared handler is therefore no longer a
difference. The useful question is stronger: can a team change a business rule
once and have Python, HTTP and MCP reject a previously permitted operation
before any dependency or handler runs?

| Family | Observed on 29 December 2026 | Consequence for Agnara |
| --- | --- | --- |
| Web frameworks: Django 6.1.4, FastAPI 0.170.2, Starlette 1.11.2, Litestar 2.25.0, Flask 3.1.3 | They own routing, middleware and hosting, and wire HTTP and MCP authorization separately. | Embed in them. Prove policy parity against FastAPI with FastMCP. |
| Validation: Pydantic 2.14.4, msgspec | Strict conversion, schema generation and compilation costs differ from the standard adapter. | Keep the schema port. Promote an optional adapter only with equal rejection behavior. |
| Agent frameworks: OpenAI Agents SDK, Google ADK, LangGraph, LangChain, Microsoft Agent Framework, Pydantic AI, CrewAI, Semantic Kernel | They cache tool lists, manage approvals and checkpoint conversations. CrewAI 1.15.56 requires Python below 3.14. | They are clients. Reauthorize every call, and never treat a conversation, tool call or role identifier as authority. |
| Durable execution and messaging: Temporal, Ray, Dapr, Celery | They own retries, leases, delivery and replay. | Integrate through stable operation keys. Do not build a scheduler in the kernel. |

**The comparison that could change the plan.** Build the same reservation
service, with one permission and one counted resource, in Agnara and in FastAPI
with FastMCP. Give both the same identity fixture, limits and errors. List the
operation, tighten the permission, retry with the old and a fresh identity, and
add a second tenant, malformed input and cancellation. Require zero
unauthorized resource acquisitions, handler entries and writes, no leaked tasks
and one receipt per success. Then compare edited files, policy declarations,
corrections and time. If both keep parity with similar effort, prefer an
embedding recipe over a new integration.

## Agents as consumers

- A coding agent reaches all eight task examples in one hop from the routers.
  The two skills cover seven of them, and either one alone covers four.
- Reading selected guide sections instead of the whole guide cost 25.9% to
  39.4% fewer tokens for the three prepared tasks. This measures input size,
  not task success.
- The five documentation tools answered in 0.09 to 0.28 ms of server time with
  454 to 973 result tokens. The lookup could offer checkout-only names under a
  published version label, which [#905](https://github.com/Blandskron/agnara/issues/905) tracks.
- Generated projects skip five app tests by default, and the modular
  instructions omit `--dependencies`, which [#904](https://github.com/Blandskron/agnara/issues/904) tracks.

No model was run. The proposed controlled study uses three clients, four arms
(plain Python or FastAPI, Agnara without specialist material, Agnara with
today's material and Agnara with section selection) and the same acceptance
suite: 180 implementation trials and 90 neutral selection trials. The section
arm advances only with at least 15% lower median total input, no safety or
lifecycle regression, and a one-sided 95% bound that excludes a success loss
above five percentage points. Any unauthorized effect fails a run.

## Field consumers

[KronMCP](https://github.com/Blandskron/KronMCP/blob/fd1764f60f85485c5f6ef90b2cffc78b1d5d5015/engine/engine.py#L145-L177)
compiles Agnara plans with its own schema adapter and owns the MCP client. Its
[manifest](https://github.com/Blandskron/KronMCP/blob/fd1764f60f85485c5f6ef90b2cffc78b1d5d5015/pyproject.toml)
requires `agnara>=1.0.4,<1.1` and `mcp>=2.4.1,<2.5`, so it does not adopt 1.1.0
by itself and cannot add `agnara-mcp`, which pins `mcp==2.2.0`. Rehearse the
core upgrade alone in a disposable consumer
([#908](https://github.com/Blandskron/agnara/issues/908)). The
[field report](https://github.com/Blandskron/agnara/blob/v1.1.0/docs/research/evolution/field.md)
describes the other Kron projects as candidate hosts.

A field result needs a willing host, a named operator and a reproducible run
from installed wheels, with no Kron package, variable or endpoint required.
Use one document-review operation. Give two viewers different rights to the
same identifier, revoke access after listing, change an approved argument and
move the service behind an independent ASGI host. Require zero denied effects,
no cross-tenant payloads, one receipt per accepted operation and cleanup of
every resource. A passing stub is a fixture result, not field evidence.

## Performance

The three local runs of the CI budget checker on one checkout show why no
conclusion follows from a single number:

| Run | Registration scaling | Compile scaling | Checker |
| --- | ---: | ---: | --- |
| First | 4.853 | 1.509 | Failed registration scaling |
| Second | 2.320 | 0.886 | Failed registration scaling |
| Third | 0.882 | 0.557 | Passed |

Each ratio divides the per-capability cost at 1,000 definitions by the cost at
100, against a limit of 1.600. Do not change the registry, loosen a budget or
publish a ranking from these runs. [#906](https://github.com/Blandskron/agnara/issues/906)
repeats them on isolated workers and covers two defects of the gate itself:
the checker accepts a record without samples, and two paired workflows watch
retired file names.

No sustained load has been validated. The protocol to use before any broader
claim: freeze payloads of 1 and 64 KiB; pin hardware, interpreter, GIL, JIT and
GC state; randomize five paired runs; warm up for 60 seconds and hold 15
minutes at 1, 8, 32 and 128 clients, plus open-loop rates at 50%, 80% and 110%
of saturation. Report queue time, P50, P95 and P99, errors with denominators,
CPU per success, peak and post-drain RSS and event-loop lag. Interrupt a worker
after one effect and before acknowledgement, and count effects from another
process. [PERFORMANCE.md](../../../PERFORMANCE.md) owns the current budgets and
measurements.

## Supply chain

Two independent build directories on the same host produced the same seven
wheels and seven source distributions, with all 14 SHA-256 digests equal and
the same SBOM digest under a fixed `SOURCE_DATE_EPOCH`. That controls
timestamps on one machine. It is not an independent-builder guarantee.

The locked runtime audit reported no known advisory on 29 December 2026. It
returned 49 third-party packages with the auditor's default interpreter and 45
with Python 3.14. Only the second set matched a clean installation, so
[#907](https://github.com/Blandskron/agnara/issues/907) requires recording the
interpreter.

## Reproduce

```bash
uv sync --locked
uv run --locked pytest tests/research tests/conformance tests/security tests/property
uv run --locked python -m scripts.research.agent_ablation --discovery
uv run --locked python scripts/research/runtime_probe.py
```

The agent measurements were taken at the revision named inside each record. To
repeat them exactly, run the script from that revision.
