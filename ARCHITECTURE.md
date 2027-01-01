# Architecture

## 1. Architectural style

Agnara uses a hexagonal / ports-and-adapters architecture around a capability execution kernel.

```text
┌───────────────────────────────────────────────────────────────┐
│                         Application                           │
└──────────────────────────────┬────────────────────────────────┘
                               │
                     Capability Registry
                               │
       ┌───────────────────────┼────────────────────────┐
       │                       │                        │
 Schema Port             Dependency Graph         Policy Engine
       │                       │                        │
       └───────────────────────┼────────────────────────┘
                               │
                    Execution Plan Compiler
                               │
                        Execution Runtime
                               │
        ┌───────────┬──────────┼─────────┬───────────┐
        │           │          │         │           │
       HTTP        MCP        A2A      Events       Tasks
        │           │          │         │           │
     adapter      adapter    adapter    adapter     adapter
```

## 2. Core domain objects

### CapabilityDefinition

Immutable declaration of a callable application capability. The implemented
fields are:

```text
id
handler
description
effects
scopes
risk
confirmation
idempotency
policies
streaming
output
```

`ExecutionPlan` compiles input annotations and the explicit `output` contract;
the declaration does not contain a transport route or task runtime. See
`docs/API_DESIGN.md` and ADR 0086.

### CapabilityRegistry

Owns registered capability definitions.

Requirements:

- deterministic registration;
- duplicate detection;
- immutable/frozen state after compilation;
- fast lookup;
- stable identifiers;
- introspection;
- no dependency on a transport.

### Invocation

Transport-neutral request to execute a capability. The implemented fields are:

```text
capability_id
payload
metadata
deadline
```

`payload` is unvalidated caller input. `deadline` is an optional finite
monotonic timestamp. The trusted principal and opaque confirmation evidence
belong to `ExecutionContext`, not caller metadata. See ADR 0022 and
`docs/API_DESIGN.md#deadlines-and-cancellation`.

### ExecutionContext

One execution's invocation, DI container, trusted principal, optional
confirmation evidence, direct idempotency option and correlation label. The
runtime generates its execution identity; the principal and confirmation
evidence remain fixed for that context's lifetime. Mutable `state` belongs to
that execution. Caller cancellation propagates through owned work.

Nested invocation derives a fresh child context under ADR 0093; it does not
grant delegation or cross-application composition. See
`docs/API_DESIGN.md#nested-invocation` and `docs/API_DESIGN.md#direct-idempotency`.

Transport-specific raw objects must not leak into general domain handlers.

If an application requires access to transport-specific data, that must occur through an explicit optional adapter capability.

### ProviderDefinition

A provider contributes a value to an execution plan. `provider(...)` returns
a `ProviderDefinition`, which an explicit `DIRegistry.bind` registers by type.

The implemented scopes are:

```text
SINGLETON
INVOCATION
```

Generator providers release resources through the scope owner's teardown
stack. Singleton resources close with their container; invocation resources
close when the owned invocation exits. Application and transient scopes are
not implemented. See `docs/DEPENDENCIES.md` for dependency graph and lifetime
rules; additional scopes require ADR approval.

### ExecutionPlan

Compiled, immutable hot-path representation of how to invoke one capability.

Example conceptual pipeline:

```text
authenticate
→ enforce policy
→ validate/coerce input
→ resolve invocation dependencies
→ invoke handler
→ validate output
→ emit telemetry
→ return canonical result
```

The implemented order is security-sensitive: pre-handler policies precede
materialization, input validation and dependency acquisition. Runtime tests
enforce it; ADR 0025 records the materialization boundary and ADR 0086 the
output contract. Telemetry surrounds execution when hooks are registered.

### Policy

Policies are independently testable rules evaluated against the capability and context.

Policy examples:

- authenticated principal required;
- required scopes;
- delegated authority;
- human confirmation;
- tenant access;
- rate class;
- allowed side effects.

### SchemaAdapter

Port between Python types and runtime/schema operations.

The core defines interfaces. Integrations implement them.

Possible adapters:

- standard Python/dataclasses;
- msgspec;
- Pydantic.

No adapter may redefine capability semantics.

### CanonicalResult / Failure

`CanonicalResult[T]` is `Success[T] | Failure`. `FailureCode` defines the ten
protocol-neutral categories; a failure carries a safe message and immutable
details. `invoke_result` wraps values, preserves explicit canonical outcomes
and redacts unexpected exceptions. Cancellation propagates. See ADR 0022.

Do not use HTTP status codes as core errors.

Transport adapters translate canonical outcomes into protocol-specific representations.

## 3. Package boundaries

The architectural name `agnara-core` refers to the kernel distributed and
imported as `agnara`; the workspace has seven distributions, as inventoried in
`docs/MATURITY.md`. The core boundary below applies to that distribution.

The lists say what each package may own. They are boundaries, not a status:
`docs/MATURITY.md` records what works today and the [roadmap](ROADMAP.md) what
is planned.

### `agnara-core`

Allowed responsibilities:

- capability model;
- registry;
- context;
- dependency graph;
- policies;
- execution planning/runtime;
- extension contracts;
- base schema interfaces;
- canonical errors;
- lifecycle.

Forbidden dependencies:

- HTTP framework;
- ASGI framework;
- MCP SDK;
- A2A SDK;
- OpenTelemetry SDK;
- Pydantic;
- msgspec;
- LLM SDK.

The standard library should be preferred aggressively here.

### `agnara-http`

Responsibilities:

- ASGI application adapter;
- routing;
- request decoding;
- response encoding;
- HTTP lifecycle;
- headers/cookies/query/path semantics;
- RFC 9457 mapping;
- OpenAPI generation;
- streaming/SSE/WebSocket features as separately approved.

`agnara-http` may depend on an ASGI utility library only after an ADR demonstrates why direct ASGI is insufficient.

The adapter's public surface is the fourteen-name composition API at the
`agnara_http` package root. It declares exposures, compiles an immutable ASGI
3 application, projects OpenAPI, and selects the reviewed built-in
documentation and Explorer surfaces. `agnara_http.composition` is an
implementation module, not a second supported import path. Third-party
provider extension and the authorized discovery endpoint remain internal;
`docs/MATURITY.md` records their real status and
`docs/HTTP_COMPOSITION.md` states the limitation.

OpenAPI and browser documentation follow this one-way projection:

```text
Capability
+ compiled HTTP Exposure
+ Schema Port output
+ explicitly publishable policy/discovery metadata
        ↓
OpenAPI 3.2
        ↓
replaceable documentation provider
```

Swagger UI, ReDoc, Scalar and any other documentation provider are optional and
replaceable. No provider is a semantic dependency of `agnara-http`, and none
may enter `agnara-core`.

### `agnara-mcp`

Responsibilities:

- MCP server projection;
- discovery;
- tools;
- resources/prompts where Agnara semantics justify them;
- MCP auth integration;
- task/MRTR mapping;
- MCP protocol-specific errors.

Prefer official protocol SDK use at the adapter boundary over reimplementing the protocol.

### `agnara-a2a`

Responsibilities:

- Agent Card / skill projection;
- A2A tasks;
- streaming;
- protocol bindings;
- A2A security/version mapping.

### `agnara-events`

Responsibilities:

- event envelope decoding and dispatch;
- delivery and settlement contracts;
- AsyncAPI projection.

Brokers, their SDKs, credentials and retry topology belong to the host under
ADR 0101. The package must not hardcode Kafka, NATS or RabbitMQ.

### `agnara-telemetry`

Responsibilities:

- OpenTelemetry bridge;
- Agnara semantic spans/events/metrics;
- correlation across transports;
- optional GenAI/MCP semantic convention mapping.

### `agnara-cli`

Responsibilities:

- project introspection;
- capability graph display;
- generated machine-readable context;
- development server command;
- schema generation;
- diagnostics.

### When a package has a public surface

A distribution's `__init__.py` re-exports names and declares `__all__` only
once its composition API has an explicit governed contract. Public does not mean
stable: provisional exports may still change in a minor release. A package
without a contract keeps its implementation in underscore-prefixed modules and
declares `__all__ = []`, which says "no public API yet" rather than leaving a
reader to guess from an empty file.

The current split:

| Package | Surface | Why |
| --- | --- | --- |
| `agnara` | public | the released kernel |
| `agnara-mcp` | public | MCP's tool and authorization shapes follow the protocol, not our design |
| `agnara-telemetry` | public | two hook classes over an OpenTelemetry contract |
| `agnara-cli` | public | supports the `agnara` console script |
| `agnara-http` | public, stable | fourteen governed composition exports; see `docs/PUBLIC_API.md` and `docs/HTTP_COMPOSITION.md` |
| `agnara-a2a` | public, provisional | eight ADR 0099 exports for the ADR 0098 profile; not a 1.x compatibility commitment |
| `agnara-events` | public, provisional | nineteen inbound event exports under ADR 0101 and ADR 0103. Hosts own broker delivery and settlement I/O. |

HTTP application examples and consumer tests use the public composition API.
Internal adapter tests may still exercise private modules; that does not make
those modules supported application imports. See the [inbound event profile](docs/EVENTS_INBOUND.md)
and [A2A profile](docs/A2A_SERVICE.md) for the limits of each provisional surface.

## 4. Allowed dependency graph

```text
agnara-core
   ▲
   ├── agnara-http
   ├── agnara-mcp
   ├── agnara-a2a
   ├── agnara-events
   ├── agnara-telemetry
   └── agnara-cli
```

Cross-adapter imports are forbidden by default.

If `agnara-http` needs MCP behavior, that behavior belongs in a composition package or application layer, not a direct dependency.

## 5. Application composition

The application object is a composition root. It owns the capability registry
and triggers compilation. The DI container, adapter surfaces and host lifespan
have their own owners, because the application must not become a god object.

### The unified exposure model

Protocol packages do **not** register exposures against the application
object, and adding a second registry to it is how it would become the god
object above. The direction is inverted: each adapter compiles its own surface
and the project aggregates the results.

```text
Agnara.compile()                    →  FrozenCapabilityRegistry
adapter compiles one named surface  →  SurfaceCompilation(surface, runtime, records)
compile_exposures(capabilities, …)  →  FrozenExposureRegistry
```

`agnara.exposure` owns the neutral half. An exposure is identified by adapter
kind, project-local surface name and adapter-local name — `http:public
POST /refunds`, `mcp:agents billing.refund` — and the kernel treats the local
name as opaque text. It validates identity, uniqueness, capability membership
and order; it parses no path and applies no tool grammar.

Two layers, and the split is the point:

| Layer | Owns | Where |
| --- | --- | --- |
| Adapter | typed declaration, protocol validation, the dispatch artifact | `agnara-http`, `agnara-mcp` |
| Kernel | neutral identity, aggregation, one frozen availability registry | `agnara.exposure` |

An adapter returns both in one value, so a route table cannot be obtained
without the records derived from it. Each adapter derives its records from its
own compiled artifact rather than from the declarations that produced it, so
neither can describe something the other does not hold.

There is no open exposure registry. Aggregation takes the complete set of
surface compilations and returns the frozen result, so late registration is
structurally impossible rather than guarded by a flag.

The registry is availability truth and nothing more. Availability, discovery,
publication and authorization stay four separate facts: presence permits no
invocation, and hiding an exposure from one viewer disables it for nobody. See
ADR 0070.

A third adapter joins by returning the same envelope. The kernel needs no
change, which is the architectural test the model has to pass — not a reason
to build one.

## 6. Startup compilation

Startup composition transforms explicit declarations into immutable plans:

1. `Agnara.compile()` freezes the capability registry.
2. `ExecutionPlan.compile()` validates signatures and dependency graphs,
   compiles input/output schemas, and prepares policies and hooks.
3. Each adapter compiles its exposures against the same capabilities; the
   composition root can aggregate the resulting neutral records.

`Http.compile()` owns HTTP plan compilation; MCP consumes plans supplied by
the application. Compilation fails before invocation on invalid declarations.
Resources are acquired lazily during execution. There is no automatic plugin
discovery or generic `START` pipeline. See ADR 0005 and `docs/API_DESIGN.md`.

## 7. Runtime phases

A runtime invocation must avoid repeated introspection.

Target:

```text
transport decode
→ locate compiled exposure
→ create invocation context
→ execute compiled plan
→ map canonical result
→ transport encode
```

## 8. Concurrency model

Requirements:

- Python 3.14;
- async-first but not async-only domain semantics;
- explicit support strategy for sync functions;
- `TaskGroup` for owned concurrent work;
- cancellation propagation;
- deadlines;
- context isolation;
- immutable registries after freeze; free-threaded CPython 3.15t is experimental.

Mutable global caches require locks or immutable replacement strategies.

## 9. Extension model

Agnara grows through explicit ports, not through a plugin loader:

| Port | Extends |
| --- | --- |
| `SchemaAdapter` | How Python types are validated, serialized and described. |
| `Policy` | Which principal and context may run a capability. |
| `TelemetryHook` | What observes an invocation, without changing its outcome. |
| `IdempotencyStore` | Where direct idempotency records live. |
| Surface compilation | How an adapter contributes exposures (section 5). |

Extensions receive immutable, compiled data and no mutation access to
internals. Hooks on the hot path are compiled into the plan, so execution scans
no registry. A general lifecycle-hook or plugin mechanism does not exist. It
needs a repeated, demonstrated need and an accepted decision first.

## 10. Discovery and documentation

Agnara exposes two distinct projections from one compiled application model.

### Protocol contracts

Each adapter projects only its exposures into the relevant protocol contract:

```text
HTTP exposures   → OpenAPI 3.2
MCP exposures    → MCP discovery
A2A exposures    → Agent Card / skills
Event exposures  → AsyncAPI
```

No protocol contract is the canonical representation of a capability.

For HTTP, `agnara-http` derives OpenAPI from the capability definition,
compiled HTTP exposure, schema port and policy/discovery metadata explicitly
approved for publication. Developers do not maintain a parallel OpenAPI file
for generated exposures.

Human OpenAPI interfaces sit behind an optional provider boundary:

```text
OpenAPI 3.2
   ├── Swagger UI provider
   ├── ReDoc provider
   ├── other evaluated provider
   └── no UI
```

The preferred production asset mode is version-pinned and self-hosted. CDN
loading is explicit opt-in with documented integrity and CSP consequences.

### Protocol-neutral introspection

Agnara also defines a read-only, versioned introspection snapshot for concepts
that OpenAPI cannot represent completely:

```text
Project
Apps
Capabilities
Exposures
Dependencies
Policies
Effects
Risk
Idempotency
Confirmation
Schemas
Transport availability
```

Core may define neutral descriptor contracts because multiple adapters and the
CLI consume them. Adapter-specific exposure details are contributed through
extension contracts; core does not import adapters.

The snapshot is a safe projection, not a dump of runtime objects. Publication
policy removes private capabilities, sensitive dependency/policy details,
secrets and unsafe examples before serialization.

An empty snapshot filtered with `DiscoveryVisibility.identity_only` has the
following wire shape. Run
[the introspection example](examples/introspection.py) for populated viewer profiles.

```json
{
  "format": "agnara-introspection",
  "version": "2",
  "filtered": true,
  "withheld_fields": [
    "apps", "dependencies", "description", "effects", "exposure_detail",
    "exposures", "inputs", "policies", "providers", "safety", "scopes",
    "type_modules"
  ],
  "project": null,
  "applications": []
}
```

`agnara.introspection` implements this contract: frozen slotted descriptors
whose fields are names, declared metadata and canonical JSON text, built from
a compiled application by `describe_app` and assembled by `snapshot`. The
format is `agnara-introspection`. Its version is independent of the package
version. Revision `"2"` records the publication decision once in
`withheld_fields` and omits the corresponding values throughout the document.
The list depends only on the selected field groups, even for an empty result.
See the [consumer migration](docs/CLI_SPEC.md#reading-snapshot-version-2)
and [descriptor contract](packages/agnara/src/agnara/introspection/descriptors.py).

Exposures are derived from the frozen exposure registry rather than described
a second time: `describe_app(..., exposures=<registry>)` reads the compiled
availability that section 5 aggregates, and transport availability follows
from it. Surface identity travels as canonical exposure detail.
`filter_snapshot` redacts deployment topology together with
the rest of the detail. A handwritten mapping of capability id to descriptors
is still accepted and is the legacy shape; it asserts what a caller remembers
composing, which is exactly the drift ADR 0070 removed.

The concept list above is executable. `tests/architecture` reads it out of
this document and checks the model against it, and asserts that no descriptor
field can be published without a named decision, so removing a concept from
either side breaks a test rather than a promise.

Building a snapshot is not publishing one. `filter_snapshot` applies a
`DiscoveryVisibility` — a visibility rule deciding which capabilities a
principal may discover, plus an explicit set of published fields — and returns
a snapshot marked `filtered`. A surface that serves a snapshot to anyone
should refuse an unfiltered one. Hiding is discovery-only and never authorizes
or deauthorizes invocation. See ADR 0046.

### Agnara Explorer

Agnara Explorer visualizes the filtered protocol-neutral snapshot. It is served
through HTTP, but HTTP and OpenAPI are not its data model.

The implemented shell is server-rendered HTML with no JavaScript, no
stylesheet and no external asset, over the same snapshot, visibility decision
and principal resolver the discovery endpoint uses. Read-only is therefore
structural rather than configured, and the content security policy can be
`default-src 'none'` with no exceptions. A hidden capability and an absent one
are the same `404`. See ADR 0052.
The CLI, agent tooling and Explorer should consume the same introspection
contract where possible.

Human UI and machine-readable discovery are separate surfaces. Deployments
must be able to disable all HTML interfaces while retaining an authorized
OpenAPI or introspection endpoint, or disable publication entirely.

Every surface that describes an application — the CLI's text, JSON, graph and
context renderings, the HTTP discovery endpoint, and MCP `tools/list` — must
agree for one viewer. `tests/integration` asserts that agreement, including
for MCP, whose scope filter predates the introspection layer and runs on its
own code path.

`agnara-http` serves the introspection snapshot through a discovery endpoint
that is authorized by construction: it takes a principal resolver, answers
`401` to an unidentified viewer unless anonymous discovery is opted into
explicitly, filters per request before serialization, and refuses a
shared-cacheable directive because the document is viewer-specific. It serves
the same document `agnara inspect --json` produces. See ADR 0049.

Visibility, schema publication, UI availability and interactive execution are
independent security decisions. Hiding an operation in a UI does not authorize
or deauthorize invocation.

See ADR 0018.

## 11. Native acceleration

Rust is not an architectural dependency.

Only introduce native code when benchmark evidence identifies a stable, high-value boundary such as:

- router lookup;
- schema encoding;
- plan dispatch;
- protocol parsing.

The Python reference behavior remains authoritative.

## 12. Architecture enforcement

CI should contain automated architecture tests ensuring:

- core does not import adapters;
- adapters do not import sibling adapters;
- no forbidden third-party packages enter core;
- public API imports remain intentional;
- cyclic package dependencies fail CI.

## 13. Project and app composition

A project mounts apps, and each app owns its capabilities:

```text
Project
   ├── App: users            → Capabilities
   ├── App: payments         → Capabilities
   └── App: recommendations  → Capabilities
```

An app is a bounded context and a registration boundary, and it is
transport-neutral. Protocol adapters compile exposures for the capabilities a
project selects, and the project aggregates them (section 5, ADR 0070). The
[application model](docs/APPLICATION_MODEL.md) owns the terminology, lifecycle
and cross-app communication rules.

## 14. App dependency direction

Within an app, dependencies point inward, and framework-specific transport code
lives at the adapter edges:

```text
adapters ──► application ──► domain
```

Across apps, another app's `application/contracts.py` is the only public Python
import target:

```text
allowed:    payments ──► users.application.contracts
forbidden:  payments ──► users.adapters.http
            payments ──► users.application.capabilities
            payments ──► users.domain.models
```

It contains transport-neutral types and Protocols the app offers;
`application/ports.py` instead describes services the app requires and remains
internal. Importing a contract is not invoking a capability, and calling
another app's handler directly bypasses its compiled policy, dependency,
deadline, telemetry and failure boundaries. ADR 0093 implements complete-result
nested invocation within one compiled application snapshot; see
`docs/API_DESIGN.md#nested-invocation`. Cross-application invocation and
delegated authority remain unsupported.

Generated projects enforce these directions with a static architecture test
that resolves both absolute and relative imports without importing application
code. ADR 0066 records the complete rule and its alternatives.

## 15. CLI and scaffolding boundary

`agnara-cli` owns project and app generation, and templates are not part of
`agnara-core`. The CLI may understand project manifests, template versions, app
architectures, installed exposures and safe file operations. Core runtime
behavior must never depend on whether code was generated by the CLI or written
by hand. See the [CLI specification](docs/CLI_SPEC.md) and
[scaffolding](docs/SCAFFOLDING.md).

## 16. Project manifest

`agnara.toml` records which apps and exposures a project declares, for the CLI
and other tools. It is not a secret store and it does not replace typed runtime
composition. The [manifest reference](docs/SCAFFOLDING.md#project-manifest)
owns its format.
