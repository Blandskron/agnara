# Explicit dependency injection and resource ownership

Run this complete example from a synchronized development checkout:

```bash
uv sync
uv run python examples/dependencies.py
```

[examples/dependencies.py](../examples/dependencies.py) uses the public core
API and local resource fixtures. No database, server or external service is
required. The trusted principal is a demonstration fixture; authentication
belongs to the application boundary.

Expected output begins with:

```text
denied: forbidden
invalid: invalid_input
first: first
second: second
failed: internal_failure
pools: 1; sessions: 3
```

The default demonstration's event line lists resource events: one pool opens, each of three calls
opens a session and reader, enters the handler, closes the reader, then closes
the session. The pool closes last. The intentional handler exception also
produces a redacted operator log on standard error.

The program then runs an independent cancellation demonstration and prints:

```text
cancelled: CancelledError
cancelled pools: 1; sessions: 1
cancelled events: ['pool.open', 'session.open', 'reader.open', 'handler.enter', 'handler.exit', 'reader.close', 'session.close', 'pool.close']
```

## Bind types before compiling plans

The application registers provider definitions explicitly:

```python
from agnara.di import DIContainer, DIRegistry
from agnara.execution import ExecutionPlan

dependencies = DIRegistry()
dependencies.bind(Pool, provide_pool)
dependencies.bind(Session, provide_session)
dependencies.bind(Reader, provide_reader)
dependencies.bind(Writer, provide_writer)
plan = ExecutionPlan.compile(app.compile()["storage.work"], dependencies)
container = DIContainer(dependencies)
```

These names refer to the classes and providers in the complete example.
The handler declares ordinary Python type annotations: `label: str` and
`fail: bool` are payload fields; `reader: Reader` and `writer: Writer` are
dependencies because their types are bound in this registry. The caller sends
only payload fields. No `Inject` annotation or application provider decorator
is required or implemented.

Every handler parameter must be positional-or-keyword or keyword-only: the
runtime calls handlers by name. This applies equally to payload fields, bound
dependencies and injected `ExecutionContext` or `CapabilityInvoker` values.
Positional-only parameters, `*args` and `**kwargs` are rejected when building
an execution plan, before acquiring resources or entering the handler.

For a callable instance, put these annotations on its `__call__` method.
Compilation, dependency resolution and introspection read the same method
contract, excluding the bound receiver. Register an instance without a
`__name__` using an explicit capability name. Its mutable application state
still needs its own ownership and concurrency discipline.

For bound instance and class methods, the receiver is already fixed by Python
and is excluded using the method's bound signature, even when the receiver has
an explicit annotation or its type has a registry binding. This applies to
handlers and providers and does not reserve names: ordinary/static parameters
named `self` or `cls`, and receiver parameters of unbound methods, retain their
explicit input/DI contracts. Class constructors need explicit provider wiring.

Binding a payload type such as `str` changes how parameters of that type are
classified. Prefer dedicated resource types, assemble bindings before plan
compilation and keep the registry unchanged during execution. An unbound
handler annotation is considered payload; it does not automatically become
a missing dependency error.

`agnara.di.provider` returns a `ProviderDefinition`, which is what `bind`
accepts. An undecorated callable is rejected. Providers declare a return
annotation; generator providers annotate their yielded resource with
`Iterator[T]` or `AsyncIterator[T]`. The explicit binding identifies the
injected type. Every provider parameter must itself be bound: providers do
not receive handler payload implicitly.
Each parameter requires a resolvable type annotation and must be
positional-or-keyword or keyword-only, because providers receive dependencies
by name. Positional-only parameters, `*args`, `**kwargs` and missing parameter
annotations are rejected during graph compilation, including on transitive
providers. Defaults do not make a provider parameter optional for DI: its
annotated type must still be bound, and the resolved dependency overrides the
default. Unreachable provider bindings are not traversed by that graph.

### Binding changes in the current checkout

In 1.1.0, a second binding silently replaced the first. This undocumented
behaviour could change which resource a handler received based on import order.
For 1.x, the checkout keeps the two-argument form for new bindings and adds a
keyword-only opt-in for intentional replacement. A duplicate raises
`DefinitionError` and preserves the original binding. To substitute a test
pool, call `dependencies.bind(Pool, test_pool, replace=True)` with a provider
definition **before** compiling plans or constructing the container.
On 1.1.0, select the provider first and bind the type once.

The checkout resolves a postponed return annotation, including the yielded
type of a generator, when declaring the provider. Make the referenced types
available in the callable's defining module at that point. An unresolved name
raises `TypeError`. The explicit binding still selects the injected type.

## Choose the implemented lifetime

Use `Scope.SINGLETON` or `Scope.INVOCATION` (the default). In the current
checkout, `provider(scope=...)` also accepts their exact string values
`"singleton"` and `"invocation"` and converts them to the enum members.
Other strings raise `ValueError` and other types raise `TypeError` at
declaration. Use the enum members on 1.1.0, where a string such as
`"singleton"` accidentally selected invocation scope.

| Scope | Reuse | Generator cleanup owner |
| --- | --- | --- |
| `SINGLETON` | One cached value per bound type in a container | Application calls `container.aclose()` |
| `INVOCATION` | One cached value per bound type in an invocation resolution scope | Runtime exits the invocation scope |

Providers are acquired lazily when an authorized, validated invocation needs
them. Compilation validates the graph without constructing resources.
The example's singleton pool survives both successful calls and the failed
call. Three session instances are created, one per call. Reader and writer
providers both depend on `Session`, forming a diamond; they receive the same
session within each call. The next call receives a fresh session.

A singleton must only depend on other singletons. Compilation rejects a
singleton that would capture an invocation resource, which might already be
closed on later calls. Invocation providers can depend on singletons.
Dependency cycles, unbound provider parameters and unresolved parameter
annotations fail at startup with a `DefinitionError` subtype. Existing
[DI compiler tests](../tests/unit/di/test_compiler.py) exercise these graph diagnostics.

For `functools.partial` wrappers of ordinary functions, bound methods or callable instances,
compilation reads annotations from the wrapped callable in its defining module
and selects parameters from the partial's actual signature. Positionally bound
arguments no longer enter the dependency graph or capability input contract.
Keyword-bound arguments remain defaults that normal Python calls can override:
an explicit DI binding still supplies its resource, and a payload parameter
retains its typed default/override behavior. Context and DI parameters remain
protected from caller payloads. Register a partial handler with an explicit
capability name because partial objects have no function `__name__`.

## Put cleanup around the yield

Providers can be synchronous functions, asynchronous functions, synchronous
generators or asynchronous generators. Functions return a value; generators
yield exactly one resource and put teardown in `finally`. Decorate the raw
generator with `provider`; the container manages its context. Do not wrap it
with another context-manager decorator first.

Callable provider instances use the same four kinds, determined by their
`__call__` implementation, including when wrapped in `functools.partial`.
Kind inspection follows the wrapped callable; execution retains the original
partial with its bound arguments and the same scope-owned resource cleanup.
Register the instance explicitly, for example
`dependencies.bind(Session, provider()(session_factory))`, with its parameter
and return annotations on `__call__`. The original instance remains the
registered callable; an async implementation is awaited and a generator
implementation enters the same owned teardown stack as a generator function.
Compilation does not execute it. A provider class passed directly is still a
constructor, rather than an invocation of one of its instances. Application
state retained by a factory needs its own ownership/concurrency discipline.
These callable-instance and partial-wrapper rules shipped in 1.0.4.

The example uses a synchronous pool generator, an asynchronous session
generator, a synchronous reader generator and an asynchronous writer function.
Only generator providers register resource teardown automatically. A returned
object's `close` or `aclose` method is not automatically called just because it
exists; use a generator provider when the application needs owned teardown.

Generator cleanup runs in reverse acquisition order. Reader closes before
the session it holds, including when the handler raises. The runtime maps
that handler error to redacted `FailureCode.INTERNAL_FAILURE`. Closing the
invocation does not close its shared pool. The application awaits
`container.aclose()` in `finally`, after invocation work has finished, to
release singleton resources. Drain owned calls before application shutdown;
this example does not race shutdown with active invocations.

### Final shutdown in the current checkout

Drain calls and streams on the owning event loop before awaiting
`container.aclose()`. A close attempt during an active resolution raises
`InvocationError` without starting shutdown. Finish that work and retry.
An overlapping close during teardown also raises `InvocationError`.

Once shutdown starts, the container clears its cache and refuses every
new `resolve_dependencies` entry with `InvocationError`, even for a handler
without dependencies. Each singleton generator gets a separate cleanup
attempt in reverse acquisition order. One failure propagates unchanged and
multiple ordinary failures raise an `ExceptionGroup`. Cancellation propagates
after the remaining attempts, with any other failures chained as its cause.
An interrupted cleanup may leave external work unfinished.

After shutdown returns or raises, another `aclose()` does nothing. Create a
fresh container for a new application lifetime. See the
[shutdown tests](../tests/unit/di/test_shutdown.py) for the failure paths.

## Cancel active work before closing the container

`demonstrate(cancel=True)` uses a fresh container and fixture state. Denied and
malformed calls still run first and acquire no resources. A task group then
owns one authorized invocation. The handler signals entry through an event
and suspends, so the caller can cancel it after the reader and session have
actually opened. No timing sleep or short deadline decides when to cancel.

The caller cancels and awaits that task. `invoke_result` propagates
`CancelledError`; it does not turn cancellation into a canonical failure.
Only this fixture caller catches its requested child cancellation and records
`demo.cancelled = True`. If the demonstration's own caller or watchdog is
cancelled, it re-raises rather than recording a successful demonstration.

The handler exits first, followed by reader and session teardown. The task
group joins the invocation before the outer `finally` closes the singleton
pool. The cancellation mode returns only the initial denial/input failures
in `demo.results`; there is no fabricated canonical cancellation result.
The retained fixture objects prove that both provider branches shared the
same session and that the pool, session and reader are closed on return.

Authorization and input validation happen before dependency resolution.
The first two calls deliberately fail those checks before anything opens.
Resources therefore cannot serve as implicit authorization, and malformed
input never enters this handler. An acquired resource is still application
state: injecting it does not define database transaction, rollback or retry
semantics.

The fixtures and their event lists belong to one demonstration and one event
loop. Real shared resources must own their synchronization and concurrency
contract. The default sequence and cancellation scenario each use one event
loop and make no free-threading, concurrent shared-resource or production
database claim. Cancellation is cooperative and does not roll back business
effects. These teardown fixtures perform no blocking I/O; they do not prove
cleanup under repeated cancellation or cleanup failures. For deadlines and
asynchronous teardown suspension, see the [deadline and cancellation guide](API_DESIGN.md#deadlines-and-cancellation).

## Evidence

[Guide tests](../tests/docs/test_dependencies_example.py) verify singleton
identity, fresh sessions across calls, diamond reuse, reverse teardown on
success/failure, redaction, application closure when caller cancellation
propagates, no leftover tasks and bounded execution outside the checkout.
The cancellation tests additionally check ordered handler/invocation/singleton
teardown and preservation of owner cancellation with no surviving tasks.
Each demonstration has a separate five-second watchdog; the cancellation
scenario owns and joins its invocation through a task group. Existing DI
compiler/resolver tests cover startup graph refusal and provider kinds.

The installed candidate-wheel consumer copies this exact source outside the
checkout and runs both modes under Python `-I`. It validates refusal outcomes,
resource identity and closed flags, the complete event trace and observed
child cancellation. Negative proofs reject fabricated cancellation, extra
resources, broken aliases and missing or reordered cleanup. Owner-cancellation
preservation remains separate checkout-test evidence. See the
[coverage matrix](INTEROPERABILITY.md#installed-candidate-wheel-guide-coverage).
