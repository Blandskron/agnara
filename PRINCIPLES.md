# Vision and engineering principles

## Vision

Agnara is a **universal capability runtime for Python**. Developers define an
application capability once. Agnara compiles the declaration into an execution
plan and projects it into transports such as HTTP, MCP, A2A, events or a direct
Python call.

The dominant web abstraction is the route: a method and a path that reach a
handler. It is excellent for HTTP, but the same business operation may also
need to be a tool for an assistant, a skill for another agent, an event
consumer, a typed internal call or an operation a person must approve.
Reimplementing it per protocol duplicates validation, policy, errors,
telemetry, tests and documentation, and the copies drift.

Agnara separates three things instead:

- a **capability** describes what the application can do;
- a **transport** describes how a caller reaches it;
- an **execution plan** describes how it is invoked safely and efficiently.

Agnara succeeds when one definition yields validation, dependency resolution,
policy enforcement, consistent errors, observability, direct test invocation,
HTTP exposure, OpenAPI, MCP exposure and agent-readable metadata, while the
business function depends on none of those protocols.

**The core should age slowly and the adapters should evolve quickly.** MCP,
A2A, OpenAPI, AsyncAPI, telemetry conventions, servers, schema libraries and
model ecosystems will keep changing. A small, stable core surrounded by
replaceable adapters is what lets an application survive that. Agnara must
never become a monolith that owns every layer of an application.

Every major design decision answers one question:

> Does this make a business capability more portable across protocols without
> coupling the domain to framework infrastructure?

If the answer is no, the feature probably belongs outside the core.

Building a modular application should feel as productive as it does in Django:
create a project, add bounded-context apps, define capabilities, attach
exposures and compile one graph. A team should grow from
`agnara app create health --architecture minimal` to
`agnara app create payments --with http,mcp` without changing the conceptual
model. Scaffolding is part of the product, not an afterthought.

The tagline is "Capability-native Python for the agentic era". Describe Agnara
as a protocol-neutral Python framework, link the [maturity matrix](docs/MATURITY.md)
for supported surfaces, and keep comparisons technical and respectful. The
name search of 31 August 2026 was preliminary and did not establish trademark
clearance. Check names, domains and registries before commercial branding or a
trademark filing.

The [roadmap](ROADMAP.md) turns this direction into dated work.

## Principles

These are architectural constraints, not slogans. Source code and tests cite
them by number, so a number is never reused.

### P1 — Capability-first

Domain operations are capabilities. Routes, tools, skills, topics, jobs and
commands are exposures. No transport may become the canonical representation
of a capability.

### P2 — Dependency inversion at every boundary

Core may define the interfaces adapters need. Adapters depend on core, and
core never imports a protocol implementation.

```text
allowed:    agnara-http → agnara    agnara-mcp → agnara    agnara-a2a → agnara
forbidden:  agnara → FastAPI, Starlette, MCP SDK, A2A SDK
```

### P3 — Minimal core

The core contains only semantics shared by several transports: capability
definitions, registry, invocation, dependency graph, execution plans, context,
policies, schema abstraction, errors, lifecycle primitives and extension
contracts. A feature that only makes sense for HTTP belongs in the HTTP
package.

### P4 — Python types are the authoring surface

Developers should not maintain parallel schemas by hand. Replaceable schema
adapters transform type information, and the core requires no specific model
library.

### P5 — Compile once, execute cheaply

Reflection, dependency graphs, signature analysis, schema compilation and
policy normalization happen at construction or startup whenever possible. The
hot path uses immutable, precompiled metadata.

### P6 — Concurrency is explicit

Free-threaded Python makes global shared mutable state unsafe by default. The
runtime documents mutable state ownership, synchronization, task-local state,
invocation scope, cancellation and deadlines.

### P7 — Structured concurrency

Background work has an owner. Unbounded orphan tasks are forbidden in core.

### P8 — Protocol semantics are not flattened

Transport-neutral does not mean pretending protocols are identical. HTTP
status and headers belong to HTTP, elicitation and multi-round requests to
MCP, and task lifecycle to A2A. Adapters map the common concepts and keep
their own extensions out of core.

### P9 — Security metadata is executable

Policies are not decoration. Risk, scopes, side effects, approval, delegation
and idempotency metadata must be available to enforcement code and to
discovery.

### P10 — Agent-readable by design

Capability metadata is machine-readable. A description is not enough: agents
need structured effects, permissions, failure modes, idempotency,
confirmation, cost and latency hints, streaming and task behavior.

### P11 — Observability is not middleware glue

Tracing surrounds the capability execution itself, so every transport produces
a common trace.

### P12 — Standards first

Prefer Python typing, JSON Schema, OpenAPI, RFC 9457, MCP, A2A, AsyncAPI and
OpenTelemetry. Do not invent a proprietary equivalent without an approved ADR.

### P13 — Provider neutrality

No model vendor, database, broker, cloud, schema library, auth provider or
HTTP server is part of the conceptual core.

### P14 — Evidence before claims

No performance, compatibility, conformance, security or scalability claim is
published without a reproducible test.

### P15 — Backward compatibility is intentional

A stable contract changes only through an explicit deprecation and a migration
path, under the [1.x compatibility contract](docs/PUBLIC_API.md#1x-compatibility-contract).

### P16 — Human-friendly and agent-friendly

Structure, APIs, errors, documentation, test names and CLI output should be
understandable to developers and coding agents alike. Agent friendliness
improves clarity. It never creates a second, hidden architecture.

### P17 — Apps model domains, not transports

An app is a bounded context. `payments`, `catalog` and `users` are valid app
identities. `http`, `api`, `mcp` and `controllers` are technical concerns.

### P18 — Convention without hidden coupling

Generators give useful conventions, but every generated boundary remains
normal Python code that can be inspected, edited and tested.

### P19 — Scaffolding is non-destructive

Generators are deterministic, support dry runs and refuse to overwrite user
work by default.

### P20 — Complexity is incremental

A simple app stays simple. The architecture allows growth into domain,
application and adapters without forcing every project to begin with maximum
ceremony.
