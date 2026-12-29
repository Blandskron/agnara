# Roadmap 2027–2030

Agnara 1.1.0 closes 2026. This file is the only plan for what comes next: what
changes, the latest date for it and when it may start early. GitHub Issues hold
the state of the work. [Maturity](docs/MATURITY.md) says what works today, and
the [December 2026 audit](docs/research/evolution/README.md) holds the evidence.

**The goal for 2030.** A team declares a business operation and its rules once,
serves it to people, applications and agents, and can stay on a supported
version for years.

| Year | What users gain | Proposed releases |
| --- | --- | --- |
| [2027](#2027-one-rule-at-every-entry-point) | The contracts of 1.1.0 hold, and authenticated callers reach the same rule over HTTP and MCP. | 1.1.x to 1.5 |
| [2028](#2028-safe-to-retry-approve-and-delegate) | Calls can be retried, approved later, delegated and audited. A2A, events and WebSocket become stable or leave. | 1.6 and 1.7 |
| [2029](#2029-longer-work-isolated-tenants-more-adapters) | Work can outlive a request, tenants are isolated, and others can build adapters and clients. | 1.8 and 1.9 |
| [2030](#2030-a-version-you-can-stay-on) | A 2.0 with a tested upgrade path, and long-term support. | 2.0 |

Release numbers are proposals. The maintainer selects each one, and decides when
to publish it, at release review under
[ADR 0095](docs/adr/0095-synchronized-releases-and-curated-changelog.md).

## How the dates work

- **A date is the latest acceptable one.** By then the work is merged to
  `develop` and ready to release. Earlier is always better.
- **Start early.** When everything in the current period is delivered or in
  review, take the next item whose start condition holds, whatever its date.
- **Never late.** "Done when" is already the minimum. If an item is at risk 30
  days before its date, drop the extras and keep the date for that minimum.
- **Each year plans eleven months.** Nothing is due in December. It absorbs an
  overrun or starts the next year early.
- **Decide before building.** An item that [Maturity](docs/MATURITY.md#vocabulary)
  still marks `RESEARCH` starts with an RFC, and its date includes that decision.
- **Changes are visible.** Only the maintainer can drop an item or weaken its
  "Done when", in a Pull Request that edits this file and says why.

Items appear in the order to start them. Everything due by 30 June 2027 has an
Issue. Later items get theirs when they start.

## Every year

| Duty | Latest date |
| --- | --- |
| Handle vulnerabilities reported privately under [SECURITY.md](SECURITY.md). | First, before any other work |
| Repair regressions in a published release, broken CI, and dependency or security alerts. | Before new work |
| Support each new MCP revision, or publish why not. One is expected on the last Tuesday of March and September. | 30 June and 30 November |
| Support each new Python version under the [support gate](QUALITY_GATES.md#python-support-gate), or publish what blocks it. One is expected every October. | 30 November |
| Rehearse the upgrade from the previous version, as the [release guide](docs/releases/README.md#compatibility-rehearsal) describes. | Before each release |
| Review this file: remove what was delivered and confirm the next period. | 30 June and 30 November |

## 2027: one rule at every entry point

1.1.0 works, but the audit found contracts that do not hold, and native HTTP
still cannot identify its caller. Fix both before adding protocols.

### By 31 January 2027: repair what 1.1.0 ships

Every item can start now. The Issues hold the evidence and acceptance criteria.

| Item | Result |
| --- | --- |
| [IDEMP-01](https://github.com/Blandskron/agnara/issues/915) | Direct idempotency stores every successful result, and a failed write never leads to a silent second effect. |
| [SCHEMA-01](https://github.com/Blandskron/agnara/issues/916) | Input is validated before any application object is built, and errors do not repeat the submitted value. |
| [IDENT-01](https://github.com/Blandskron/agnara/issues/918) | The kernel refuses invalid identities, and an invoker ends with its invocation. |
| [DI-01](https://github.com/Blandskron/agnara/issues/917) | A closed container stays closed, and ambiguous dependency declarations fail at startup. |
| [ADAPT-01](https://github.com/Blandskron/agnara/issues/919) | Adapters refuse at startup the capabilities they can never serve. |
| [DISC-01](https://github.com/Blandskron/agnara/issues/920) | Discovery says when a safety field is withheld instead of showing a low-risk default. |
| [EVT-05](https://github.com/Blandskron/agnara/issues/921) | The event consumer uses bounded memory and settles every delivery, including during shutdown. |
| [CLI-01](https://github.com/Blandskron/agnara/issues/922) | Every name the CLI accepts produces a project that installs. |
| [SUPPLY-01](https://github.com/Blandskron/agnara/issues/923) | Release builds use pinned inputs, and dependencies are audited between releases. |
| [EVID-01](https://github.com/Blandskron/agnara/issues/935) | The raw evidence for Python 3.15 support has a permanent copy before GitHub starts deleting it on 10 March 2027. |

### By 31 March 2027: trust the tools and the evidence

Every item can start now.

| Item | Result |
| --- | --- |
| [DX-01](https://github.com/Blandskron/agnara/issues/904) | The default test command of a generated project runs every generated test, and its documented commands work. |
| [REL-02](https://github.com/Blandskron/agnara/issues/907) | The dependency audit records its interpreter and matches a clean installation. |
| [TOOL-01](https://github.com/Blandskron/agnara/issues/927) | `scripts/agent.py` respects blockers, priority and lease ownership. |
| [AX-01](https://github.com/Blandskron/agnara/issues/905) | Documentation lookup never offers a name the installed release lacks. |
| [PORT-00](https://github.com/Blandskron/agnara/issues/908) | A consumer that owns its MCP client can move to the current core, with the cost recorded. |
| [PERF-01](https://github.com/Blandskron/agnara/issues/906) | The performance gate refuses incomplete records, and registration is measured again on isolated machines. |
| [OBS-01](https://github.com/Blandskron/agnara/issues/924) | Streaming outcomes are counted correctly, and MCP and A2A failures reach the operator log. |
| [HTTP-01](https://github.com/Blandskron/agnara/issues/925) | Numbers, lengths and origins are decoded strictly at the HTTP boundary. |
| [A2A-01](https://github.com/Blandskron/agnara/issues/926) | A deeply nested A2A message gets a fixed parse error. |

### By 30 June 2027: let real callers in

| Item | Today | Done when | Can start |
| --- | --- | --- | --- |
| [HTTP-02](https://github.com/Blandskron/agnara/issues/929) · Authenticated callers on native HTTP | [Every native HTTP call is anonymous](docs/HTTP_COMPOSITION.md#baseline-limitations), so a capability with scopes always answers 403. | JSON, SSE and WebSocket routes serve an authorized caller, refuse one without the scope, and refuse an unknown one before reading the body. The application still verifies credentials. | After IDENT-01 |
| [POLICY-01](https://github.com/Blandskron/agnara/issues/930) · Custom policies declared with the capability | [The decorator has no `policies` argument](docs/research/evolution/README.md#one-rule-three-entry-points). | The experiment in `tests/research/test_policy_parity.py` passes through the decorator and also covers A2A and events. | Now |
| [MCP-01](https://github.com/Blandskron/agnara/issues/931) · Current SDK and the March 2027 revision | The adapter pins `mcp==2.2.0`, so it [cannot share an environment](docs/research/evolution/README.md#field-consumers) with a host that needs 2.4. | The adapter installs next to a host that needs another supported SDK version, and the official client passes the conformance suite on the new revision. | SDK pin now. Revision with the SDK betas, expected in mid-February |
| [SEC-01](https://github.com/Blandskron/agnara/issues/932) · Evidence for tenants, revocation and interruption | [The boundaries are documented](docs/THREAT_MODEL.md) but never exercised together. | Two tenants, revoked access, an expired approval and cancellation produce no unauthorized read or write and no leaked resource on any entry point. | After HTTP-02 |
| [PORT-01](https://github.com/Blandskron/agnara/issues/933) · A public comparison | FastAPI also [serves one function over HTTP and MCP](docs/research/evolution/README.md#where-agnara-competes). | The same service is built in both, one permission is tightened after discovery, and the results are published whatever they show. | After HTTP-02 and POLICY-01 |
| [DOC-01](https://github.com/Blandskron/agnara/issues/934) · A manual for the current release | The [reference manual](index.html) covers 1.0.4, in Spanish only. | Each release ships a manual in Spanish and English that names its version, and CI fails when a public name or signature no longer matches it. | Now |

### By 30 September 2027: serve agents completely

| Item | Today | Done when | Can start |
| --- | --- | --- | --- |
| **MCP-02** · Ready-made MCP hosting | [Applications wire the SDK transports themselves](docs/MCP_TOOLS.md#not-supported). | One documented call serves streamable HTTP or stdio, the official client completes a call, and shutdown leaves no open resource. | After MCP-01 |
| **MCP-03** · A complete tool contract | [No output schema, annotations, pagination or progress](docs/MCP_TOOLS.md#not-supported). | Published output schemas validate real results, annotations never claim less risk than the capability declares, and large catalogs are paged. Progress and notifications follow the revision in force. | After MCP-01 and DISC-01 |
| **TEST-01** · Testing utilities | [No first-party harness](docs/MATURITY.md#other-surfaces). | Generated projects test a result, a refusal before effects and cleanup over direct calls, HTTP and MCP without assembling a container by hand. | After DI-01 |
| **COMPOSE-01** · Composed capabilities behind adapters | A capability that calls others works directly, but [no adapter can serve it](https://github.com/Blandskron/agnara/issues/919). | HTTP, MCP, A2A and events serve it under the same policy, depth and cancellation rules as a direct call. | After ADAPT-01 |
| **HTTP-03** · Everyday HTTP | [Repeated values and several files are refused](docs/HTTP_COMPOSITION.md#baseline-limitations), and a route cannot choose its success status. | Routes declare repeated values, several files, the success status and response headers. OpenAPI describes them, and capabilities stay free of HTTP types. | Now, starting with a decision record |
| **CLI-02** · Develop and diagnose from the command line | [Several commands are only proposed](docs/CLI_SPEC.md#proposed-commands), the manifest has no format version, and `doctor` rejects A2A and events. | Each proposed command is built or removed from the specification, the manifest states its format version, and `doctor` covers every published adapter. | After CLI-01 and DX-01 |

### By 30 November 2027: prove it outside this repository

Python 3.16 and the September MCP revision, listed under
[every year](#every-year), also fall in this period.

| Item | Today | Done when | Can start |
| --- | --- | --- | --- |
| **FIELD-01** · Independent applications | [There is no field evidence](docs/research/evolution/README.md#field-consumers). | One Kron application and one unrelated application, installed from published packages, show the same refusals and cleanup and report what the migration cost. Neither needs a Kron package. | After SEC-01 and PORT-01 |
| **QA-01** · Tests that prove they catch mistakes | [No mutation lane exists](QUALITY_GATES.md#mutation-testing). | A scheduled lane mutates policies, dependency scopes, error mapping and execution order, and fails above an agreed number of survivors. | Now |
| **AX-02** · Measured value for coding agents | [Only reading cost was measured](docs/research/evolution/README.md#agents-as-consumers), not task success. | The registered study runs within an approved budget, and its result is published, positive or not. | After AX-01 and DX-01, with a budget approved by the maintainer |
| **GOV-01** · Continuity | [One person](GIT_WORKFLOW.md#pull-request-review-model) reviews, merges and publishes, and no document says which versions get security fixes. | Access recovery for the repository and registries is rehearsed, a second person can review and publish, and [SECURITY.md](SECURITY.md) lists the versions that get fixes. | Now, by the maintainer |

## 2028: safe to retry, approve and delegate

Agents retry, wait for people and act for someone else. Make the three safe, and
settle the surfaces that are still experimental.

### By 30 June 2028: effects that survive a restart

| Item | Today | Done when | Can start |
| --- | --- | --- | --- |
| **IDEMP-02** · Idempotency across restarts | [The reference store lives in one process](docs/API_DESIGN.md#direct-idempotency). | A supported store, outside the kernel, passes a public conformance suite. With two processes sharing it, a crash at any point leaves one effect or an explicit unknown outcome, never a silent repeat. | After IDEMP-01 |
| **IDEMP-03** · Safe retries over every adapter | [HTTP and MCP accept no key](docs/MATURITY.md#kernel--agnara). | A key sent over HTTP, MCP or an event gives the same replay, conflict and refusal as a direct call, and never reveals another caller's result. | After HTTP-02 and IDEMP-01 |
| **AUDIT-01** · A record of who did what | [There is no audit trail](docs/MATURITY.md#kernel--agnara). | Every allowed, refused, failed and cancelled call leaves one record with actor, capability, decision and outcome, without payloads. A declared rule covers a sink that fails. | After HTTP-02 |
| **SCHEMA-02** · Pydantic models | [Pydantic and msgspec are experiments](docs/MATURITY.md#other-surfaces). | An optional package passes the standard adapter's conformance tests with equal refusals, and the kernel stays free of the dependency. The same decision adopts or declines msgspec. | After SCHEMA-01 |
| **EVT-01** · Events under failure | [Settlement cannot guarantee durable effects](docs/EVENTS_INBOUND.md#verification-and-limits). | Against two brokers, interruptions before the commit, after it and before the acknowledgement leave every delivery accounted for, with bounded retries. | After EVT-05 and IDEMP-02 |
| **STABLE-01** · A2A, events and WebSocket: promote or withdraw | [All three are experimental](docs/MATURITY.md#distributions). | Each has an accepted decision backed by field evidence: a stable contract, or removal with a migration note. None stays experimental by default. | A2A and WebSocket after FIELD-01. Events after EVT-01 |

### By 30 November 2028: approval and delegation

| Item | Today | Done when | Can start |
| --- | --- | --- | --- |
| **CONF-01** · Approve now, run later | [An approval cannot resume a call](docs/MCP_TOOLS.md#not-supported). | An approval bound to one call, one person and one deadline resumes exactly that call over HTTP and MCP, even after a restart, and works once. | After IDEMP-02 |
| **DELEG-01** · An agent acts for a person | [RFC 0005](docs/rfc/0005-protocol-neutral-delegation.md) is a draft. | The RFC is accepted and implemented. Authority can only shrink along the chain, and policies and audit records see both the agent and the person. | RFC review now. Code after HTTP-02 and AUDIT-01 |
| **PERF-02** · Capacity numbers | [No sustained load has been validated](docs/research/evolution/README.md#performance). | The published load protocol runs on pinned machines. Latency, memory after drain and recovery after a killed worker are reported with their limits. | After PERF-01 |

## 2029: longer work, isolated tenants, more adapters

With identity, retries, approval and audit in place, Agnara can support work that
lasts, customers that must not mix and adapters written elsewhere.

### By 30 June 2029: lasting work and tenants

| Item | Today | Done when | Can start |
| --- | --- | --- | --- |
| **TASK-01** · Work that outlives a request | [Only the boundary is decided](docs/MATURITY.md#mcp--agnara-mcp). Durable state belongs to the application (ADR 0102). | A caller starts, follows, cancels and collects long work over HTTP, MCP and A2A with one contract, while an engine chosen by the application owns execution. | After IDEMP-02 and CONF-01 |
| **TENANT-01** · Tenant isolation | [The kernel has no tenant concept](docs/MATURITY.md#kernel--agnara). | The tenant is part of the identity used by policies, idempotency, audit and telemetry, and a cross-tenant suite passes on every entry point. | After IDEMP-03 and AUDIT-01 |
| **NEXT-01** · No surprises in 2.0 | 1.x [cannot remove a stable name](docs/PUBLIC_API.md#1x-compatibility-contract). | Everything 2.0 would remove or change is deprecated in a published 1.x release, with its replacement and a migration example, at least twelve months ahead. | After STABLE-01 |

### By 30 November 2029: an ecosystem

| Item | Today | Done when | Can start |
| --- | --- | --- | --- |
| **ADAPT-02** · Adapters built by others | [Extensions have no contract or trust model](docs/MATURITY.md#other-surfaces). | A public contract and conformance kit let an adapter written outside this repository pass the same refusal, cleanup and discovery tests. Documentation providers follow the same rule. | After TEST-01 and STABLE-01 |
| **CLIENT-01** · Typed clients | [No client generation](docs/MATURITY.md#other-surfaces). | Python and TypeScript clients generated from the capability snapshot handle every canonical failure and detect an incompatible server. | After DISC-01 and HTTP-03 |
| **FREE-01** · A decision on free-threaded Python | [Experimental, with blocked packages on Windows](docs/research/python-315-validation.md#free-threaded). | Each platform is declared supported or unsupported under the [support gate](QUALITY_GATES.md#python-support-gate), from maintained lanes that verify the GIL is off. | When `pywin32` and `cryptography` publish compatible Windows wheels |

## 2030: a version you can stay on

Python 3.14, today's minimum, stops receiving security fixes in October 2030.
The year is planned around that date.

### By 30 June 2030: decide with evidence

| Item | Today | Done when | Can start |
| --- | --- | --- | --- |
| **MAJOR-01** · Decide 2.0 | No major version is assumed. | An accepted ADR lists each break with its reason and replacement, or records that 1.x continues. A candidate runs in the FIELD-01 applications. | After NEXT-01 |
| **MIGR-01** · Upgrade with a command | Migration notes are applied by hand. | A command rewrites what is safe to change, reports the rest and changes nothing in a dry run. The FIELD-01 applications upgrade with it. | After NEXT-01 |

### By 30 November 2030: long-term support

| Item | Today | Done when | Can start |
| --- | --- | --- | --- |
| **LTS-01** · Long-term support | No long-term window is published. | A policy states which line gets security fixes, until when and how fast reports are answered. The proposal is at least twelve months for the last 1.x line after 2.0. | After GOV-01 |
| **PY-01** · A new minimum Python | The minimum is 3.14. | The first release after 3.14 support ends requires a newer version. The proposal is 3.16, because 3.15 ends only a year later. | With MAJOR-01 |
| **MAJOR-02** · Publish 2.0 | — | If MAJOR-01 accepts it, 2.0 is published with the migration command and the support policy. | After MAJOR-01, MIGR-01 and LTS-01 |
| **PLAN-01** · The next plan | — | A roadmap for 2031 to 2034 replaces this one. | After MAJOR-01 |

## Dates set by others

Checked in primary sources on 29 December 2026.

| Date | Event | Consequence here |
| --- | --- | --- |
| 10 March 2027 | GitHub deletes the first CI files behind the [Python 3.15 evidence](docs/research/python-315-validation.md) | EVID-01 |
| 30 March 2027 | [MCP revision](https://modelcontextprotocol.io/development/roadmap) targeted by its maintainers | MCP-01 |
| 4 May 2027 | First beta of [Python 3.16](https://peps.python.org/pep-0826/) | Start testing 3.16 |
| 28 September 2027 | MCP revision expected by its [six-month cycle](https://modelcontextprotocol.io/community/release-cycle) | Due by 30 November |
| 5 October 2027 | Python 3.16.0, and the last regular fix for [3.14](https://peps.python.org/pep-0745/) | Due by 30 November |
| 3 October 2028 | Last regular fix for [Python 3.15](https://peps.python.org/pep-0790/) | Security fixes only from then on |
| October 2030 | End of security fixes for Python 3.14 | PY-01 |
| October 2031 | End of security fixes for Python 3.15 | Why 3.16 is the proposed minimum |

A2A plans a 1.1 without a date in its
[roadmap](https://a2a-protocol.org/latest/roadmap/). STABLE-01 takes the version
in force when it is decided.

## Not planned

| Idea | Why |
| --- | --- |
| Model calls, prompts or agent orchestration | Agents are callers. The framework does not reason ([principles](PRINCIPLES.md)). |
| A workflow engine, scheduler, broker or ORM | The application owns them (ADR 0102). Agnara connects through stable operation keys. |
| CORS, compression, static files, sessions and proxy trust | The server, the proxy or ASGI middleware already provide them (ADR 0072). |
| HTTP/2 and HTTP/3 | The ASGI server decides. |
| MCP resources, prompts and sampling, streams in both directions, content negotiation and range requests | No application has asked for them yet. |
| Loading plugins automatically | It would run code that nobody composed explicitly. |
| Native code | Only after a measured bottleneck and an ADR ([policy](PERFORMANCE.md#rust-policy)). |

An idea returns through a feasibility Issue with two independent applications
that need it, a defined behavior on failure and a prototype that can be removed.
The written outcome is adopt, defer or reject.
