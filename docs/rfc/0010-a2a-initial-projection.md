# RFC 0010 — Initial A2A projection boundary

- Status: Partly answered
- Date: 2026-10-28
- Tracking: GitHub Issue #683
- [Original options, sources and evaluation plan](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/rfc/0010-a2a-initial-projection.md)

The provisional [complete-result service](../A2A_SERVICE.md) implements the
initial profile. The following sections preserve the proposed
[wire contract](#wire-contract), [provisional API](#provisional-surface)
and [disconnect recipe](#disconnect-ownership). The [SDK study](../research/a2a-initial-feasibility.md)
and the guide's installed-wheel and loopback checks bound the evidence.

## Open questions

- Which additional hosts and protocol revisions have reproducible evidence?
  What compatibility guarantees would justify promoting the exports?
- Which authorization and key-management rules would permit filtered or signed
  cards? How would discovery avoid revealing private capabilities?
- What state, cancellation and error contracts would additional interaction
  modes require? Evaluate tasks and streaming separately from complete results.
  [Delegation](0005-protocol-neutral-delegation.md) remains a separate question.

## Threat and acceptance matrix

| Boundary | Evidence required for changes |
| --- | --- |
| Skill versus dispatch | Another skill ID, capability ID or tenant claim cannot redirect an invocation. Recognized continuation/routing fields fail without effects; unrecognized fields are ignored and cannot select work. |
| Publication and authority | Hidden capabilities, fields and deployment details never reach serialized cards. A visible skill still refuses an unauthorized caller before DI/handler effects. |
| Credential and identity isolation | Two concurrent callers cannot share principal, confirmation, metadata or correlation state. Message/context/task IDs cannot select execution identity or cross-owner state. |
| Shape and resource limits | Malformed, mixed, excessive and unsupported parts/modes fail before application effects; valid scalar/object/list/null outputs round-trip through the chosen envelope. |
| Failure and redaction | Every canonical category has an asserted protocol mapping; invalid outputs and unexpected exceptions disclose no secret values, paths or diagnostics. |
| Lifecycle | Success, failure, deadline, caller cancellation and disconnect prove bounded ownership, joined tasks and same-loop cleanup. No task record or replay promise is fabricated. |
| Protocol truthfulness | Card interfaces/flags match served behavior; unsupported revision/operation and no-task cases follow the reviewed required-operation matrix. |
| Packaging and boundaries | Core imports no SDK; sibling adapters are not dependencies. The exact SDK pin, public exports and installed-wheel tests match the accepted contract. |

## Wire contract

The following constraints come from proposed ADR 0098. See the [current guide](../A2A_SERVICE.md) for supported use.

### D1 — Scope, revision and binding

The first profile serves one binding, JSON-RPC 2.0 over HTTP, at protocol
revision `1.0` exactly. It answers `SendMessage` with one immediate `Message`
and never creates a `Task`. Streaming, push notifications, extended cards,
extensions, signed cards, HTTP+JSON and gRPC remain unserved and unadvertised.

An admission gate owned by the adapter runs before the SDK dispatcher. It
compares the `A2A-Version` header with the reviewed set `{"1.0"}` by exact
`Major.Minor` and returns `VersionNotSupportedError` (`-32009`) otherwise.
An empty header means revision `0.3` (section 3.6.2, required) and is refused
the same way. This replaces the SDK validator, which A2A-01 observed accepting
`1.99` on a `1.0` interface. Adding a revision needs a reviewed record and its
own tests.

### D2 — Dispatch is fixed by composition

A surface is composed with exactly one complete-result capability and its
compiled plan, recorded as an ADR 0070 exposure. No request field selects
work. Skill IDs, `tenant`, metadata, extensions, message text and claimed
identities are never dispatch inputs. A deployment that needs several
capabilities composes several surfaces at distinct URLs. A multi-skill
dispatcher needs its own decision.

Unknown request fields are ignored, as section 5.7 recommends for forward
compatibility. This resolves a conflict with RFC 0010, which proposed
rejecting "extra routing selectors". Because dispatch is fixed, an
unrecognized field cannot change which capability runs. The A2A-01
observation that the SDK discards a synthetic `capabilityId` is therefore
the intended outcome, not a gap. The admission gate does not re-parse raw
JSON to look for extra keys. RFC 0010 is updated accordingly.

**Recognized** fields that imply behavior outside the profile are refused
before invocation; see D6. Rejecting them is not a dispatch decision; it stops
the server from silently running a fresh invocation for a request that
expected state.

### D3 — Input envelope and numeric domain

The request message must have `role: ROLE_USER` and exactly one `Part`
carrying `data` whose value is a JSON object of capability inputs. That object
is the only input source. Part `metadata`, `filename` and `media_type` (when
present it must be `application/json`) select nothing.

The SDK parses `data` as protobuf `Value`, which has one double-precision
number type. With the inspected protobuf 7.36.2 runtime, every JSON number
reaches Python as `float`: `5` arrives as `5.0`, and `9007199254740993`
arrives as `9007199254740992.0`. Without normalization, any capability with an
`int` parameter would reject every well-formed call. The adapter applies one
documented conversion before the compiled input contract runs:

- a finite float with an integral value and magnitude at most
  `2**53 - 1` becomes `int`;
- any other finite float stays `float`;
- an integral value of magnitude `2**53` or more is refused as
  `invalid_input`, because it may already have been rounded; this also
  refuses legitimate values such as `1e20`;
- booleans, strings, `null`, objects and arrays pass unchanged.

The compiled input contract remains authoritative: the adapter never invents
defaults, coerces strings or fills dependency parameters. The standard
schema's existing rule that accepts a JSON integer for a declared `float`
then applies unchanged. Exact
values outside this domain must be modelled as strings by the application;
the adapter never stringifies a number. A fractional `5.5` passed to an `int`
parameter still fails validation in the kernel.

The A2A-01 report recorded the rounding. The integral-float observation was
reproduced with the same isolated environment on 2026-10-28 by parsing
`{"a": 5, "c": 9007199254740993}` with `google.protobuf.json_format`. A2A-03
must turn both into regression tests through the official client.

### D4 — Successful output envelope

A successful outcome becomes one agent `Message` (`role: ROLE_AGENT`) with a
fresh server-generated `messageId` and one `data` part whose value is
`{"result": value}`, with `mediaType` `application/json`. The value has
already passed the plan's output contract (ADR 0086). The envelope keeps the
ADR 0043 rules: explicit JSON built-ins only, tuples become arrays, no cycles,
the binding's depth ceiling (D7), and `null` stays distinct from an absent
part.

Integers outside `±(2**53 - 1)` and non-finite floats cannot be carried
faithfully by `Value` and become a redacted `internal_failure` instead of a
rounded success. Clients see integral numbers serialized as JSON numbers that
protobuf may render with a fractional part (`5.0`); this is a property of the
binding, not a change to the capability contract. The response sets no
`contextId` and no `taskId`. A2A-03 showed that the official client accepts a
message without `contextId` at the inspected pin. If a later pin does not, a
fresh opaque value per response is the fallback, never an echo of client input.

### D5 — Authentication, principal and policy

The host authenticates the caller in front of the adapter, as with HTTP
composition. A missing or invalid credential is refused there with HTTP `401`
and a challenge for the declared scheme (section 3.3.2, required), before the
SDK parses a body. The adapter takes a required, explicit principal resolver
over the authenticated request scope and has no anonymous default. A
deployment that wants an anonymous surface must say so.

SDK `ServerCallContext.state`, raw headers and credentials never reach the
capability context. A2A-01 observed the default context builder copying
headers, including `Authorization`, into SDK state; the adapter's handler
reads only the resolved principal. The adapter's context builder replaces the
default and copies exactly one header into SDK state: the already-admitted
`A2A-Version`, which the SDK's version validator reads from there. Without it,
every request is treated as revision `0.3` and refused (A2A-03). No other
header, and never a credential, enters SDK state. Card `securitySchemes` and
`securityRequirements` are public metadata configured at composition and grant
no authority. The kernel evaluates policy, confirmation and input validation
before dependency acquisition and handler effects (ADR 0024, AGENTS.md
security discipline).

The first profile has no confirmation evidence channel. Composition refuses a
capability declared with `Confirmation.REQUIRED`. With `Confirmation.POLICY`, a
resulting `INTERACTION_REQUIRED` outcome is refused as in D6; it never becomes
an `INPUT_REQUIRED` or `AUTH_REQUIRED` task.

### D6 — Failure table

Failures are JSON-RPC error objects, never a successful `Message` wrapping an
error. The representation is the one the SDK dispatcher can emit at the
inspected pin: it selects the JSON-RPC code from the exception type and builds
the `google.rpc.ErrorInfo` detail itself, with domain `a2a-protocol.org` and a
reason from its own table (A2A-03). The Agnara category travels in
`ErrorInfo.metadata` as `{"agnaraCode": "<failure_code>"}`, and clients that
need the category read it there. Error `data` never carries canonical
`Failure.details`, validation paths, values, exception text or policy
internals.

The adapter's handler must not let any exception other than an SDK
`A2AError` escape. The dispatcher answers any other exception with its raw
`str(e)` as the message, which would leak exception text. Every unexpected
path, including failures while building the response, becomes the redacted
`internal_failure` row below.

**Protocol input, decided before invocation:**

| Condition | Outcome | Basis |
| --- | --- | --- |
| Body exceeds the byte limit (D7) | HTTP `413`, no JSON-RPC body | Profile |
| Invalid JSON / invalid request object | `-32700` / `-32600` from the SDK | JSON-RPC 2.0 |
| Unknown method | `-32601` | JSON-RPC 2.0 |
| `A2A-Version` empty or not in `{"1.0"}` | `-32009` | Section 3.6.2, required |
| `message.taskId` present | `-32001` `TaskNotFoundError` | Section 3.4.2, required: no tasks exist |
| `message.contextId` present | `-32004` `UnsupportedOperationError` | Section 3.4.1, required: reject, do not generate |
| `referenceTaskIds` or message `extensions` non-empty | `-32004` | Profile |
| `configuration.taskPushNotificationConfig` present | `-32003` | Section 3.3.4, required |
| `acceptedOutputModes` non-empty and excludes `application/json` | `-32005` `ContentTypeNotSupportedError` | Section 3.3.2 |
| A text, raw or URL part, or a non-JSON `mediaType` | `-32005` | Section 3.1.1 |
| Zero or several parts, a non-object `data`, `role` not user, non-empty `tenant`, or JSON depth over the limit | `-32602` Invalid params | Section 3.3.2 validation |
| Number outside the D3 domain | `-32602`, `agnaraCode` `invalid_input` | Profile |

`historyLength` and `returnImmediately` have no effect on a direct `Message`
(section 3.2.2) and are ignored. Request and message `metadata` are untrusted
and are not forwarded.

**Canonical capability outcomes** (`agnara.execution.result.FailureCode`):

| `FailureCode` | JSON-RPC code | SDK `ErrorInfo.reason` | `metadata.agnaraCode` | Message |
| --- | --- | --- | --- | --- |
| `invalid_input` | `-32602` | `INVALID_PARAMS` | `invalid_input` | Canonical caller-safe message |
| `unauthenticated` | `-32603` | `UNKNOWN_ERROR` | `unauthenticated` | Canonical message |
| `forbidden` | `-32603` | `UNKNOWN_ERROR` | `forbidden` | Canonical message |
| `not_found` | `-32603` | `UNKNOWN_ERROR` | `not_found` | Canonical message |
| `conflict` | `-32603` | `UNKNOWN_ERROR` | `conflict` | Canonical message |
| `rate_limited` | `-32603` | `UNKNOWN_ERROR` | `rate_limited` | Canonical message |
| `interaction_required` | `-32603` | `UNKNOWN_ERROR` | `interaction_required` | Fixed text "Interaction required"; no interaction request is serialized |
| `unavailable` | `-32603` | `UNKNOWN_ERROR` | `unavailable` | Canonical message |
| `timeout` | `-32603` | `UNKNOWN_ERROR` | `timeout` | Canonical message |
| `internal_failure` | `-32603` | `INTERNAL_ERROR` | `internal_failure` | Fixed text "Internal error" |

Only `invalid_input` and `internal_failure` use a JSON-RPC code whose
meaning matches. The other eight categories share `-32603` because the SDK
cannot emit anything else for them. A caller distinguishes them by
`agnaraCode` and the canonical message, never by the code alone.

`unauthenticated` here is a policy outcome after the host accepted a
credential; host authentication failures are HTTP `401` (D5). Unexpected
handler exceptions, output-contract violations and unrepresentable results
reach this table only through the kernel's redacting result path, as
`internal_failure`. `not_found` describes an application resource and is
unrelated to `TaskNotFoundError`. A2A-03 asserts every row through the
official client; A2A-03 did so at this pin.

**Other operations**, as observed for the stateless fixture in A2A-01:

| Operation | Outcome | Basis |
| --- | --- | --- |
| `GetTask`, `CancelTask` | `-32001` for any ID | Sections 3.1.3, 3.1.5, 3.3.2: does not exist or is not accessible |
| `ListTasks` | Empty list, empty `nextPageToken`, after host authentication | Section 3.1.4 |
| `SendStreamingMessage`, `SubscribeToTask` | `-32004` | Section 3.3.4, required |
| Push-configuration methods (4) | `-32003` | Section 3.3.4, required |
| `GetExtendedAgentCard` | `-32004` | Section 3.3.4, required with the flag false |

### D7 — Limits and deadlines

The admission gate reads at most a configured number of body bytes before
the SDK parses, with a default of 1 MiB. At the inspected pin (protobuf
7.36.2), the SDK's JSON parser refuses input `data` parameters nested more
than 47 container levels with `-32602`, before invocation, across both the
native `upb` (`cp310-abi3`) and pure-Python (`py3-none-any`) backends. By
contrast, `SendMessageResponse` fails beyond 31 nested `dict` levels in
`result` under native `upb` while accepting deeper nesting under the
pure-Python backend selected on free-threaded CPython 3.15t (`cp315t`), and
`upb` applies a higher limit to nested arrays than to nested objects. To keep
the profile contract deterministic across interpreters, wheel variants and
container shapes, the adapter enforces both ceilings explicitly (`47` nested
container levels per input parameter in `normalize_input` and `31` nested
container levels for `result` in `project_output`) before protobuf conversion,
while also retaining the `SendMessageResponse` wrapper check as defense in
depth so any lower binding limit returns the redacted `internal_failure`
instead of raw SDK exception text. Applications whose outputs can nest beyond
31 levels must not use this surface. Both figures remain bounded by the
dependency pin and must be re-measured whenever protobuf or the SDK changes.
Each invocation runs under a required, configured deadline with a default of
30 seconds; expiry yields `timeout` through the existing cooperative deadline
model ([deadlines](../API_DESIGN.md#deadlines-and-cancellation)). Deployments may lower these
values. Raising them is allowed but documented as their own risk. These defaults
are starting points to be measured in A2A-03, not benchmarked guarantees.

### D8 — Agent Card publication

The card is public, unsigned and identical for every caller. Composition
requires explicit public metadata: card `name`, `description` and `version`,
plus the skill's `id`, `name`, `description` and at least one tag (section 4.4,
required fields). Missing metadata fails composition. Nothing falls back to
docstrings, capability IDs or definition text, and hidden fields are filtered
before construction (ADR 0046).

The card publishes exactly one `AgentInterface` with binding `JSONRPC`,
`protocolVersion` `"1.0"` and the URL supplied by the host; request headers
never choose that URL. All capability flags are `false`. Input and output
modes are `["application/json"]`. The ETag covers the full serialized public
bytes, and the host chooses the `Cache-Control` policy; A2A-01 observed the SDK
emitting none. Per-caller cards, signatures and the extended card need
separate decisions.

### D9 — Identifiers

The response `messageId` is a random UUID generated per response. Client
`messageId`, `metadata` and any tenant value are untrusted correlation data.
They are never an Agnara execution identity, idempotency key, principal or
resumption token, and they are not echoed into the response. The kernel's
execution ID is not exposed on the wire. Transport idempotency
(section 3.3.1, optional) is not offered.

### D10 — Handler tier and lifecycle

The adapter implements the SDK's lower-level `RequestHandler` interface rather
than `DefaultRequestHandler`. For this profile, the default V2 handler's
active-task, queue and store machinery would be configured and then never
used, and its input-mode validation is off by default. The adapter's handler
implements exactly D3–D6, and A2A-03 re-tests every check the default handler
would otherwise have provided.

The handler owns no background work and no task state. Each `SendMessage`
awaits its invocation inside the request task, so cancellation of that task
propagates to the owned work (RFC 0010 lifecycle). A socket disconnect is not
itself task cancellation: the A2A-04b2 Uvicorn/h11 fixture does not cancel an
active handler when the peer closes. The configured kernel deadline still
cancels waiting work and releases invocation resources; an immediate
disconnect-cancellation policy needs explicit host ownership. The host creates
the SDK routes, admission gate, handler and container on one event loop inside
its ASGI lifespan. On shutdown it stops accepting requests, lets in-flight
invocations finish or cancels them at the deadline, closes SDK resources and
then the container. No process-global registry is used.

## Provisional surface

Proposed ADR 0099 defines the provisional interface.

### D1 — Stability: provisional

Every `agnara_a2a` export is classified `provisional` in
[public-api.json](../public-api.json), the first use of that term. A
provisional name is governed, importable and checked like a stable one, but
its signature and behaviour may change in a minor release after a reviewed
decision. It is not part of the 1.x compatibility promise. A module is either
entirely provisional or entirely stable; promotion to `stable` needs its own
record after A2A-04b evidence.

### D2 — Exports

| Name | Kind | Mirrors |
| --- | --- | --- |
| `A2a(app, *, surface="default")` | Exposure declaration at the composition root | `Mcp` |
| `A2a.skill(capability, /, *, id, name, description, tags)` | Publishes the surface's single capability | `Mcp.tool` |
| `A2a.compile()` / `A2a.compile_surface()` | Returns the `A2aSkillExposure`, or it with its ADR 0070 record | `Mcp.compile*` |
| `A2aSkillExposure` | Frozen capability plus explicit skill metadata | `McpToolExposure` |
| `A2aAgentCard(name, description, version)` | Explicit agent-level card metadata | — |
| `A2aDefinitionError` | Composition refusals, a `DefinitionError` | `McpToolDefinitionError` |
| `build_a2a_app(exposure, plans, di_container, *, card, url, principals, challenge, timeout=30.0, max_body_bytes=1048576, card_cache_control=None)` | Returns an ASGI 3 application | `build_mcp_server` |
| `A2A_PROTOCOL_VERSION`, `SUPPORTED_A2A_PROTOCOL_VERSIONS`, `A2A_PYTHON_SDK_VERSION` | Exact identities | MCP constants |

A surface serves exactly one capability (ADR 0098 D2): a second `skill` call
fails, and so does compiling an empty surface. Skill and card fields are
required, non-empty and never derived from definition text (ADR 0098 D8). A
capability declared with `Confirmation.REQUIRED` is refused at `skill` time
(ADR 0098 D5). Unlike `Mcp`, there is no tool-name table to freeze, so
`compile()` returns the single exposure rather than a mapping.

### D3 — Principal resolver and challenge

`principals` is a required `Callable[[Mapping[str, Any]], Principal | None]`
over the ASGI scope, the same shape as the HTTP discovery and Explorer
resolvers. The host authenticates in front of the application and leaves its
result in the scope; the resolver maps it to a `Principal`. Returning `None`
answers `401` with `challenge` as the `WWW-Authenticate` value before the body
is read, which is the ADR 0098 D5 refusal. A surface that should be anonymous
returns an explicit anonymous principal; there is no default. Any other return
type is a programming error and raises `TypeError`.

### D4 — Mounting and lifecycle

`build_a2a_app` returns an ASGI application that answers JSON-RPC at its root
and the public card at `/.well-known/agent-card.json`. The host mounts it at
`url`, which the card publishes verbatim. The application owns no background
work, no task state and no SDK resource needing shutdown; the host owns the DI
container and closes it after the application's lifespan (ADR 0098 D10).
`card_cache_control` passes the host's `Cache-Control` choice to the SDK's card
route, which already emits an `ETag`.

### D5 — Dependency pin

`agnara-a2a` declares `a2a-sdk[http-server]==1.3.0`, under ADR 0010's exact-pin
rule, and `docs/distributions.json` records it as the adapter's third-party
requirement. The workspace lock resolves it jointly with every other member
and adds protobuf 7.36.2, the runtime the ADR 0098 D7 ceilings were measured
on. The adapter imports Starlette's `Router` and `Request` directly, because
the SDK's route factories return Starlette routes; Starlette arrives through
the `http-server` extra and is not declared separately. The kernel imports
nothing new.

## Disconnect ownership

Proposed ADR 0100 bounds the opt-in host recipe.

Recommend an **explicit host-owned policy around a dedicated A2A ASGI
surface**, while retaining the current deadline-owned adapter behavior by
default. The initial proposal/prototype was reviewed in PR #710; follow-up
Issue #711 provides a copyable application-owned recipe and exact-source
installed-wheel/host evidence. This is not a supported framework wrapper or
public API, and it does not change this record's `Proposed` status.

### D1 — Composition and authority

The host chooses the policy at composition, after installing its trusted
authentication result in the scope. A request cannot enable or disable it.
The policy reads no credentials, selects no principal, evaluates no capability
policy and classifies no business failure. The adapter and kernel retain all
their existing authentication, materialization, authorization, DI and output
contracts. Discovery metadata never grants authority.

The application recipe wraps only HTTP POST calls to the dedicated surface. GET/card
and lifespan traffic pass through with the original callables. It does not
claim support for other middleware stacks, generic HTTP streaming, WebSockets,
MCP, A2A tasks or other hosts and bindings.

### D2 — One lazy receive owner with bounded buffering

A request owns one application task and one receive-pump task in a
`TaskGroup`. Only the pump calls the underlying ASGI `receive`. It starts
reading only after the application first requests input. A refusal before
that point can return without reading any body; starting an eager monitor
before authentication would change that boundary and is rejected.

A capacity permit and a one-slot FIFO allow at most one queued or currently
being received event, in addition to whatever event the application already
owns. The pump cannot read the next event while the slot is full. The original
event object, bytes and `more_body` marker pass through unchanged and in order.
There is no second JSON parser or whole-body copy. Existing host chunk limits
and the adapter's total-body limit remain necessary; an event-count bound is
not a new byte bound. All mutable state belongs to one request/event loop.

If an application stops consuming an incomplete body while the slot is full,
the pump deliberately does not drain more data merely to find a disconnect.
Detection can then wait for the next application read. The target A2A gate
consumes the body before entering a capability; a generic application that
starts long work with unread input is outside this evidence.

### D3 — Cancellation and joining

When the receive owner observes `http.disconnect` before a terminal response
has completed, it cancels the pending application task and joins its cleanup.
It stops and joins the pump when the application ends. Success, application
errors, receive/send errors and caller cancellation all leave through the same
structured owner; no detached watcher or global connection registry is used.

The outer host may suppress only the `CancelledError` it deliberately caused
for a disconnected peer. Cancellation of the outer request owner still
propagates, including when it races with disconnect-triggered cleanup.
Non-cancellation exceptions propagate through `TaskGroup`; the recipe does
not serialize their diagnostics or turn them into a canonical business error.
An infrastructure error-response/logging policy remains the host's concern.

### D4 — Completed responses and races

Completion means the final `http.response.body` event with `more_body=False`
has been accepted by the downstream `send`. Headers alone do not complete a
response. A completed response or an already finished application wins over
a later disconnect, and its remaining cooperative cleanup is joined without
adding a disconnect cancellation.

This matters because Uvicorn can return `http.disconnect` from `receive`
after a response completes, even when this is not evidence of a new peer
failure. The wrapper must not interrupt successful-response cleanup on that
signal. A transport `send` error is preserved as an error, not fabricated as a
capability outcome. Completion is an observed ASGI boundary, not proof that a
remote client consumed or persisted the response.

### D5 — Limits and effects

Cancellation is cooperative. The policy cannot interrupt blocking synchronous
code or force a handler/provider that suppresses cancellation to terminate.
The kernel deadline and host shutdown ownership remain independent safeguards;
the recipe adds no replacement timeout. Body size bounds do not establish
a read-time bound for a slow peer; hosts still own appropriate admission and
read/shutdown timeouts.

Cancelling work does not roll back effects already performed, establish
delivery, provide durable execution or make retries safe. Client message IDs
remain untrusted correlation values, not idempotency keys (ADR 0098 D9).
Applications must decide whether disconnect cancellation fits their operation
and persistence contracts. The policy grants no authorization, confirmation or
transactional guarantee.
