# API design contract

See the examples for [deadlines](#deadlines-and-cancellation), [nested calls](#nested-invocation) and [idempotency](#direct-idempotency).

This document records the constraints for public API changes. The
[public manifest](public-api.json) owns canonical exports and stability;
[maturity](MATURITY.md) owns implementation status. Use the
[runnable examples](../examples/README.md) for executable syntax.

## Authoring and composition

- An app represents a bounded context. A capability declares business intent;
  HTTP and MCP exposures are selected explicitly at composition.
- Compile declarations, schemas, dependencies and policies before invocation.
  Compiled registries and execution plans are immutable snapshots.
- Bind dependency types explicitly in `DIRegistry`. Handlers remain independent
  of transport SDKs; providers and containers have explicit lifecycle owners.
- Declare `output=...` for a checked result or stream unit. A return annotation
  alone does not establish an output contract. JSON conversion is an explicit
  schema boundary; direct Python invocation preserves Python values.
- Authenticate principals at a trusted host boundary. Scope, policy and
  confirmation checks precede dependency acquisition and handler effects.
  Risk/effect metadata and discoverability never grant authority.
- Invocation results and failures are protocol-neutral. Caller cancellation
  propagates; deadlines are cooperative and do not preempt synchronous work.
- Pull-based streams own producer and dependency cleanup. HTTP SSE projects
  that contract; another protocol needs its own reviewed projection.
- Nested complete-result invocation uses one compiled application snapshot,
  fresh child identity/context and independent policy/confirmation evaluation.
  Cross-application calls and delegated authority remain unsupported.
- Discovery is filtered before serialization. OpenAPI projects HTTP exposures;
  protocol-neutral introspection and optional human documentation remain distinct.
- Profiles select generated adapters, not different app runtime classes.
  Scaffolding is deterministic, supports dry-run and refuses overwrite by default.

These constraints follow [architecture](../ARCHITECTURE.md) and the
[decision records](adr/README.md). The implementation must not accidentally
create a second public API through internal modules or transport-specific types.

## Current usage references

Keep executable instructions in their owning guides instead of duplicating
partial examples here.

| Task | Canonical guide |
| --- | --- |
| Declare and invoke a capability | [Core quick start](../packages/agnara/README.md), [minimal runnable source](../examples/minimal_capability.py) |
| Input/output schemas and Python/JSON boundaries | [Schema contracts](SCHEMA_CONTRACTS.md) |
| Explicit providers and teardown | [Dependencies](DEPENDENCIES.md) |
| Confirmation with independently verified evidence | [Confirmation](CONFIRMATION.md) |
| Invocation deadlines and caller cancellation | [Deadlines](#deadlines-and-cancellation) |
| Execution telemetry | [Telemetry](TELEMETRY.md) |
| Same-snapshot nested invocation | [Nested invocation](#nested-invocation) |
| Explicit direct idempotency | [Direct idempotency](#direct-idempotency) |
| HTTP composition and documentation | [HTTP composition](HTTP_COMPOSITION.md) |
| HTTP streaming | [HTTP SSE](HTTP_COMPOSITION.md#sse-example) |
| Direct Python streaming | [Direct streaming](DIRECT_STREAMING.md) |
| MCP discovery and invocation | [MCP tools](MCP_TOOLS.md), [conformance evidence](MCP_TOOLS.md#conformance-evidence) |
| Filtered protocol-neutral discovery | [Introspection](CLI_SPEC.md#filtered-capability-discovery) |
| Runtime inside an existing web framework | [Embedding](EMBEDDING.md), [interoperability boundary](INTEROPERABILITY.md) |
| Project/app generation and CLI output | [CLI specification](CLI_SPEC.md), [scaffolding](SCAFFOLDING.md), [manifest](SCAFFOLDING.md#project-manifest) |

The [API reference](API_REFERENCE.md) lists classified exports; it is not a
replacement for executing a guide against the installed distribution versions.
Current-checkout evidence does not establish behavior in a historical wheel.

## Proposing new syntax

Compare the proposal with the current manifest, guides and architectural
constraints. Record undecided semantics in a scoped RFC and the accepted
contract in an ADR before implementation. Add a runnable example, compatibility
decision and relevant validation before publishing an export.

The [roadmap](../ROADMAP.md) and
[open RFC questions](rfc/README.md) track future work. They do not authorize
unsupported imports, decorators, constructors or CLI commands. Superseded API
sketches are available through Git history rather than the active usage path.

## Deadlines and cancellation

Run the complete example from a synchronized development checkout:

```bash
uv sync
uv run python examples/deadlines.py
```

[examples/deadlines.py](../examples/deadlines.py) uses governed public imports,
one compiled execution plan and an explicitly owned DI container. Its principal
is a trusted local fixture, not an authentication implementation. No network,
database or business data is changed.

The first four output lines are:

```text
success: done
denied: forbidden
timeout: timeout
cancelled: CancelledError
```

The final event list contains three repetitions of `session.open`,
`handler.enter`, `handler.exit`, `session.close`: one for success, one for the
expired deadline and one for caller cancellation. The scope-denied call adds
no events.

### Supply an absolute monotonic deadline

`Invocation.deadline` is a finite absolute timestamp in the running event
loop's monotonic clock. Compute a duration budget at the composition boundary:

```python
import asyncio

from agnara.execution import ExecutionContext, Invocation, invoke_result

deadline = asyncio.get_running_loop().time() + 30
invocation = Invocation(plan.definition.id, {"wait": True}, {}, deadline=deadline)
context = ExecutionContext(invocation, container, principal=actor)
outcome = await invoke_result(plan, context)
```

Here `plan`, `container` and `actor` are the explicit application-owned objects
from the example. A value of `30` alone is not a thirty-second timeout. Wall
clock timestamps from `time.time()` or calendar dates use the wrong clock.
`None` means no invocation deadline. `context.remaining_time()` reports the
remaining duration clamped to zero, or `None` without a deadline; reading it
does not enforce a timeout.

The runtime wraps policy evaluation, input binding, dependency construction
and handler execution in the invocation deadline. `invoke_result` returns a
canonical `Failure` with `FailureCode.TIMEOUT` when execution raises
`TimeoutError`; the lower-level `invoke` boundary raises the exception instead.
A handler's own `TimeoutError` uses the same canonical category, so this result
alone does not identify which boundary exhausted its budget.

### Cancellation belongs to the caller

The example starts the invocation inside an `asyncio.TaskGroup`, waits for an
event proving handler entry, then cancels and awaits the task. It catches
`asyncio.CancelledError` only at that caller boundary so it can print the
demonstrated outcome. `invoke_result` propagates cancellation; it does not
return a canonical failure for it. The example also re-raises cancellation of
its own caller, including the watchdog's cancellation. In ordinary application
code, propagate cancellation after any caller-owned cleanup unless that boundary
deliberately owns and handles the cancellation.

The task group owns and joins the work. There is no fire-and-forget invocation,
and the handler blocks on an event rather than a timing sleep. A separate
five-second `asyncio.timeout` watchdog bounds the demonstration. Its expiry
would fail the run; it is not one of the displayed invocation results.

### Cleanup is owned and cooperative

The explicit `Scope.INVOCATION` async-generator provider yields a `Session`
fixture and releases it in `finally`. The invocation exits the handler before
closing its dependency scope, including on timeout and cancellation. The
composition root closes the application container in its own `finally` with
`await container.aclose()`. Container shutdown also owns singleton teardown
when singleton providers are configured; this example uses only invocation
resources.

Deadlines use cooperative asyncio cancellation. Synchronous handlers and
providers run inline and can block the event loop; a deadline cannot forcibly
interrupt them. Even an already-expired direct invocation can acquire a
resource and enter the handler before its first suspension. The example
deliberately demonstrates that behavior with `loop.time() - 1`, avoiding a
race over a short positive timeout. A deadline is not authorization or an
assurance that no work began.

The teardown fixture awaits an already-set event, so cleanup needs no timing
delay. Real cleanup can take additional time, raise, or be interrupted by
further cancellation. Neither deadlines nor this example promise a hard
wall-clock termination bound for arbitrary application code. Releasing a
resource does not roll back completed business effects; transactions,
idempotency and recovery require explicit application design.

### Evidence and limits

[The guide tests](../tests/docs/test_deadlines_example.py) check canonical
outcomes, propagated cancellation, exact resource lifecycle order, no effects
for scope denial, container shutdown, no leftover tasks and execution from
outside the checkout. Existing execution tests cover the underlying deadline
and cancellation contracts. These are direct invocation checks on the current
Python baseline, not HTTP/MCP timeout, streaming, distributed cancellation or
free-threading evidence.

For related ownership boundaries, see [nested invocation](#nested-invocation)
and [HTTP SSE lifecycle](HTTP_COMPOSITION.md#sse-example). No new API or dependency is introduced.

## Nested invocation

Use `CapabilityInvoker` when a handler needs to invoke a capability from the
same compiled application. The child executes its compiled plan, including
authorization, input validation and dependency cleanup.

### Run the nested call

From the repository root with Python 3.14:

```bash
uv sync
uv run python examples/nested_invocation.py
```

The complete [example](../examples/nested_invocation.py) imports only governed
public APIs and needs no server or external service. Its output is:

```text
authorized: Summary: A-1: widget; handlers=['summary', 'product']
child denied: Product unavailable: forbidden; handlers=['summary']
parent denied: forbidden; handlers=[]
```

### Compose at startup

1. Register `catalog.summary` and `catalog.product` on one `Agnara` application.
2. Freeze the registry with `app.compile()`.
3. Compile each definition into an `ExecutionPlan` with the same `DIRegistry`.
4. Construct `CapabilityRuntime` with that snapshot, its plans and the
   application-owned `DIContainer`.
5. Invoke the parent through `runtime.invoke_result(context)` and close the
   runtime in `finally` with `await runtime.aclose()`.

The summary handler explicitly requests `CapabilityInvoker`. It awaits
`invoker.invoke(CapabilityId.parse("catalog.product"), {"sku": sku})` to enter
the child's plan. Calling the Python `product` function directly would bypass
the child's capability policies and lifecycle.

### Read the outcomes

The summary requires `summary:read`; the product requires `catalog:read`.
Having the first scope allows the parent handler to run but does not authorize
the child. The example records handler calls so the denied paths demonstrate
that the protected code did not execute.

The child returns a canonical `Success` or `Failure` to its parent. This
example deliberately maps a child failure into a fallback summary string.
Consequently the outer invocation succeeds with `Product unavailable:
forbidden`; this does not mean the child succeeded. Applications must choose
their own business behavior for an unavailable child.

The principals are local fixtures. A real application must authenticate callers
at its host boundary and construct their authority from verified identity.

### Ownership and limits

In the current checkout, await each nested call inside its owning handler.
Use the injected invoker. Constructing one yourself does not open a handler
scope. Once the handler returns, raises or is cancelled, an invocation
started through a retained invoker returns `FailureCode.CONFLICT` before
target lookup, policy, dependencies or effects. This includes a coroutine
created inside the handler and first awaited after its exit. Reusing the
same execution context for another call does not reactivate an old invoker.

Each child receives a fresh execution context, identity and invocation DI
scope, and evaluates its own policy. Parent confirmation evidence and
idempotency configuration do not propagate. A child deadline can only shorten
the parent's deadline; cancellation propagates through awaited child work.

This contract supports complete results in the same compiled application.
Streaming children, cross-application calls and delegation are unsupported.
It provides no durable workflow, transaction or automatic retry mechanism.
See [ADR 0093](adr/0093-nested-capability-invocation-contract.md) and
[current maturity](MATURITY.md) for the full boundary.

### Verify

```bash
uv run pytest tests/docs/test_nested_invocation_example.py
uv run python scripts/check_public_imports.py examples/nested_invocation.py
```

The installed candidate-wheel lane in
[`tests/release/test_integrated_dogfooding.py`](../tests/release/test_integrated_dogfooding.py)
also copies this exact example unchanged into an external consumer directory.
It runs under Python `-I` after all seven local wheels are installed together,
with installed-package provenance and governed imports checked separately.

The structured consumer calls `demonstrate` for the three principal cases
above and an additional caller with no scopes. It validates exact canonical
outcomes, including successful parent fallback when the child is denied,
nonempty distinct root execution identities and independent ordered handler
traces. Parent denial runs neither handler; child denial runs only the parent.
Execution is bounded and each case must leave no additional tasks running.
Negative validation proofs reject changed results, leaked refusal diagnostics,
shared/missing identities, changed effects and shared mutable trace lists:

```bash
uv run pytest tests/release/test_nested_invocation_guide_artifact.py
uv run pytest tests/release/test_integrated_dogfooding.py
```

This is evidence against wheels built from the reviewed candidate source,
not against previously published PyPI artifacts. The guide consumer observes
root identities and handler effects; it does not independently verify child
context/identity, DI resource closure, cancellation or deadlines. Those remain
outside the minimal guide consumer's evidence. It adds no transport, host or
delegation support.

A separate [nested resource reference consumer](../tests/reference_apps/nested_resource_lifecycle.py)
also runs against installed candidate wheels. Its seven cases check child
context/identity isolation, separate invocation resources, a shared singleton,
refusal before child resources, redacted failures and nested cancellation.
It checks child teardown before parent resumption or unwind, then invocation
cleanup before singleton shutdown. Its own caller's cancellation must propagate
rather than be mistaken for the child cancellation the fixture requested.
The deterministic owner-cancellation race is covered separately by
[the focused tests](../tests/release/test_nested_resource_lifecycle.py).
This fixture does not extend the guide, add deadline evidence or establish
cross-loop/thread, transport or delegation support.

## Direct idempotency

Agnara can reuse a successful direct invocation when the application supplies
an explicit idempotency option. The [runnable example](../examples/direct_idempotency.py)
shows this with a simulated order capture. It makes no payment or network call.

### Run it

From the repository root with Python 3.14:

```bash
uv sync
uv run python examples/direct_idempotency.py
```

The result is:

```text
first: receipt-1
duplicate: receipt-1
changed_input: conflict
permission_lost: forbidden
other_principal: receipt-2
effects: [('A-1', 2500), ('A-1', 2500)]
concurrent_first: receipt-1
concurrent_contender: conflict
concurrent_permission_lost: forbidden
concurrent_duplicate: receipt-1
concurrent_effects: [('A-1', 2500)]
```

The duplicate returns the first receipt and retains its logical execution
identity; the handler runs once for Alice. Reusing the key with a different
amount conflicts. Losing `orders:write` blocks reuse because policy runs again
before the store is consulted. Bob can use the same key because his verified
principal identity defines a separate namespace.

### Observe a concurrent contender

The second demonstration, `demonstrate(concurrent=True)`, uses a fresh runtime
and process-local store on the same event loop. A task group owns the first
invocation. Its handler signals entry, then waits on an event before recording
the simulated effect. While that invocation holds the reservation, the caller
awaits a second invocation with the same principal, key and fingerprint.

The contender returns `FailureCode.CONFLICT` with the safe message
`idempotency request is already in progress`. It does not wait for the receipt
or enter the handler. This differs from the sequential changed-input conflict,
whose message identifies a different request. An unscoped matching caller is
still forbidden while the reservation is held: policy precedes store lookup.

The caller then releases the first handler and awaits its success. A later
duplicate reuses that receipt and logical execution identity. The refusal has
its own execution identity; it does not disclose the holder's identity. Exactly
one simulated effect is recorded in this second demonstration.

Events establish the overlap without sleeps or a race over scheduling. A
five-second watchdog fails the demonstration if it cannot progress. Task-group
exit joins or cancels owned work before the runtime closes in `finally`.
The watchdog is separate from the example's lease TTL; this does not test
lease expiry or prove a bound on arbitrary handler or cleanup code.

### What the application owns

The example compiles `orders.capture` once, then constructs each
`ExecutionContext` with a fresh `Invocation` and explicit
`IdempotencyInvocation`. Its `IdempotencyScope` binds four inputs:

- the compiled capability identity;
- the authenticated principal identity;
- an approved selector key for this logical attempt;
- a SHA-256 fingerprint of a canonical form containing every caller-controlled
  business input.

The caller's metadata and correlation IDs are never treated as selectors or
authentication. In an actual host, authenticate the caller before creating
`Principal`, authorize the operation, and decide which caller key to accept.
Keep the fingerprint serialization stable across processes and deployments.

Every `AnonymousPrincipal` shares the identity `"anonymous"`, including
callers with different metadata. An authenticated principal named
`"anonymous"` would use that same namespace. With the same store, capability,
key and fingerprint these callers can read the same receipt. Reserve that
name and authenticate distinct callers before enabling reuse for private
results. Omit the selector when you cannot isolate callers.

The application owns the result codec. `ReceiptCodec` encodes only this
capability's successful receipt string. Current policy, confirmation and
input checks precede every store access, including replay.

### When a write is uncertain

In the current checkout, returning `Success(receipt)` or `receipt` stores
the same payload. A replay validates the decoded payload against the current
compiled output contract and retains the original execution identity.
Invalid stored data produces a redacted `UNAVAILABLE` without running the
handler. The runtime never retries automatically.

Share one store instance across attempts. When a handler returns successfully
but encoding or publication fails, `invoke_result` returns `UNAVAILABLE`.
Cancellation during publication still propagates. Even after the lease
expires, a matching call can only read a confirmed receipt or encounter a
conflict while the outcome remains uncertain. A changed fingerprint cannot
unlock the key. Reconcile the effect with the system that performed it
before deliberately issuing a new key. Creating a fresh store per request
loses this protection.

Confirmed receipts expire normally. A handler that raises, returns `Failure`
or is cancelled before returning still abandons its reservation. The handler
owns recovery for any partial work in those cases. Once it returns a success,
even output validation or dependency cleanup failure keeps the key blocked.
Unresolved keys consume capacity until the store is retired. See
[ADR 0105](adr/0105-direct-idempotency-publication.md) for limits and store
lifetime requirements.

`InMemoryIdempotencyStore` is a process-local demonstration store: it loses
records on restart and cannot coordinate multiple workers. The TTL values are
example values, not deployment guidance. A durable store must preserve the
atomic claim, completion, expiry and stale-reservation rules from
[ADR 0089](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/docs/adr/0089-pluggable-idempotency-storage.md).

### Scope

This is the implemented **direct, complete-result** path from
[ADR 0091](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/docs/adr/0091-operational-idempotency-runtime.md). Agnara's HTTP
and MCP adapters do not accept an idempotency selector. It does not add a
retry policy, durable execution or transaction ownership.

### Validation evidence

The installed candidate-wheel lane in
`tests/release/test_integrated_dogfooding.py` copies this exact example outside
the checkout and loads it under Python `-I`. Its consumer checks canonical
successes and refusals, nonempty execution identities, duplicate identity reuse,
principal isolation and the exact two sequential effects. It also runs the
concurrent scenario, checking the complete in-progress refusal, denial, later
receipt/identity reuse and exactly one effect. Negative proofs in
`tests/release/test_direct_idempotency_guide_artifact.py` reject missing or extra
outcomes, changed receipts, incorrect identities/refusals, leaked holder identity
or diagnostics, and missing or extra effects. The focused guide tests separately
verify runtime closure and joined tasks after success, owner error and cancellation.

Run the focused checks with:

```bash
uv run pytest tests/docs/test_direct_idempotency_example.py tests/release/test_direct_idempotency_guide_artifact.py tests/release/test_integrated_dogfooding.py
```

This is sequential and event-gated concurrent evidence in one process and one
event loop. It does not validate threads, multiple workers, durable storage,
lease expiry, restart recovery or HTTP/MCP selectors. No surviving tasks are
permitted; independent runtime/resource-close checks remain checkout-test
evidence. See the [coverage matrix](INTEROPERABILITY.md#installed-candidate-wheel-guide-coverage)
for the shared provenance and public-import gates.
