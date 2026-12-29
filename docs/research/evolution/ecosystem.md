# Where Agnara should compete and where it should integrate

Research snapshot for [issue 903](https://github.com/Blandskron/agnara/issues/903)
on 2026-12-29, against [develop at f002a77](https://github.com/Blandskron/agnara/tree/f002a774f37e230e2d7df02056b5479755322006).

**The most useful comparison is a change of permission after discovery.**
FastAPI [added MCP in 0.169.0](https://github.com/fastapi/fastapi/pull/17036)
on 27 December. Its [MCP guide](https://fastapi.tiangolo.com/tutorial/mcp/)
shows one function exposed twice and explains why HTTP dependencies and MCP
authentication need separate wiring. A shared function is already available
to teams using FastAPI. Agnara can test a stronger proposition. Can a team
change a business rule once and have Python, HTTP and MCP reject a previously
permitted operation before any business dependency or handler runs?

Use that question to evaluate the [compiled execution contract](../../API_DESIGN.md).
Keep the [host boundary](../../INTEROPERABILITY.md) explicit. Credential
verification, model decisions, transactions, durable state and queue ownership
stay with their respective hosts. Give clients the smallest filtered set of
capabilities that covers the task. Every call still needs a fresh decision.

## Scope and method

For each project, the version links to the Python distribution observed on
PyPI. The snapshot pairs the PyPI JSON API's current release with the
published files and Python requirements. To repeat, query
`https://pypi.org/pypi/{distribution}/json` and record `info.version`,
`info.requires_python`, filenames, upload dates, hashes and yanked flags.
Use the versioned pages below to compare with a later observation. Server
versions have separate links. Mechanism links point to upstream documentation
read on the audit date and may change independently of the pinned releases.

The last column proposes experiments. None of these upstream versions gains
an Agnara support claim from this comparison. Match the installed dependency
graph, host, transport and workload before drawing conclusions. The
[maturity matrix](../../MATURITY.md) owns support status.

## Web frameworks and validation

FastAPI and Litestar compete directly for typed API projects. Django and
Flask are alternatives at the application level. Existing web applications
can also keep their routes and embed an explicitly owned execution runtime.

| Project and Python package | Upstream evidence and trade-off | Proposed test or decision |
| --- | --- | --- |
| [Django 6.1.4](https://pypi.org/project/Django/6.1.4/) | [Async views](https://docs.djangoproject.com/en/6.1/topics/async/) can require thread adaptation under synchronous middleware. | Extend the [view fixture](../../../examples/django_embedding.py) through real middleware. Keep transactions in the host. Measure bridge time and verify that cancellation closes resources on their owning loop. |
| [FastAPI 0.170.2](https://pypi.org/project/fastapi/0.170.2/) | [Yield dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/) can close before or after sending. Earlier release saves resources when the response no longer needs them. | Match authentication and authorization on both transports. Separately check a stream that needs its resource through the final item, including disconnect. |
| [Starlette 1.11.2](https://pypi.org/project/starlette/1.11.2/) | [ASGI lifespan](https://www.starlette.io/lifespan/) brackets serving. Request state is a shallow copy, so nested mutable objects can remain shared. | Use as a minimal ASGI baseline. Run two viewers concurrently and check isolation, then verify shutdown after clients and streams close. |
| [Litestar 2.25.0](https://pypi.org/project/litestar/2.25.0/) | [Named dependencies](https://docs.litestar.dev/latest/usage/dependency-injection.html) make injection explicit. Name matching and scoped overrides still affect resolution. | Change an input name to match a provider key. Require unambiguous public input schemas and an early diagnostic for ambiguous registration. |
| [Flask 3.1.3](https://pypi.org/project/Flask/3.1.3/) | [Default WSGI async views](https://flask.palletsprojects.com/en/stable/async-await/) end their loop on return and cancel unfinished tasks. | For a WSGI pilot, compare per-call setup with a separate service. Exclude designs that share a live container across loops. Record setup and network costs separately. |
| [Pydantic 2.14.4](https://pypi.org/project/pydantic/2.14.4/) | [TypeAdapter](https://docs.pydantic.dev/latest/concepts/type_adapter/) can validate, serialize and emit schemas. Constructing it incurs schema analysis. | Reuse the [existing prototype](../../../experiments/pydantic_schema_adapter.py). Compare cold compilation and warm strict validation separately. Check rejected coercions, error paths and output fidelity before comparing times. |

The [installed-wheel harness](../../../tests/release/test_integrated_dogfooding.py)
pins Django 6.1.4, FastAPI 0.141.1, Starlette 1.6.0 and Litestar 2.24.0.
Its FastAPI fixture predates the MCP feature. Retain those pins for regression
evidence and resolve a separate comparison environment for the current stack.
Resolve FastAPI and its compatible transitive Starlette together. Independently
observed package versions need not form a solvable environment.

## Agent frameworks as clients and orchestration hosts

These projects overlap in tool registration and execution. The integration
point is a published, filtered operation or a local application bridge. Model
selection, conversation history, planning, human interfaces and routing among
agents can evolve independently.

| Project and Python package | Upstream evidence and trade-off | Proposed test or decision |
| --- | --- | --- |
| [OpenAI Agents SDK 0.30.0](https://pypi.org/project/openai-agents/0.30.0/) | [MCP filters and caching](https://openai.github.io/openai-agents-python/mcp/) can reduce discovery traffic. Local MCP approval callbacks lack the specific call arguments. | Revoke permission after a cached listing. Check fresh authorization and verify exact arguments at the service. Measure list latency with and without caching. |
| [Google ADK 2.17.1](https://pypi.org/project/google-adk/2.17.1/) | [Confirmations](https://adk.dev/tools-custom/confirmation/) correlate responses with calls and, on resume, invocation IDs. The guide lists session backend limitations. | Start with a supported session backend. Verify the approver independently and reject changed inputs, expired approvals and responses for another invocation. |
| [LangGraph 1.3.6](https://pypi.org/project/langgraph/1.3.6/) | [Checkpoints](https://docs.langchain.com/oss/python/langgraph/persistence) recover graph progress when backed by persistent storage. In-memory state ends with the process. | Restart between a committed effect and a checkpoint. Require one business effect and measure recovery time under a persistent checkpointer. |
| [LangChain 1.7.1](https://pypi.org/project/langchain/1.7.1/) | [MCP clients](https://docs.langchain.com/oss/python/langchain/mcp) distinguish in-process, local executable and remote URL targets. Each grants different host access. | Allow only configured targets. Check discovery, invocation and cleanup separately for each available transport. Report unsupported transports explicitly. |
| [Microsoft Agent Framework 1.29.0](https://pypi.org/project/agent-framework/1.29.0/) | [Workflow checkpoints](https://learn.microsoft.com/en-us/agent-framework/workflows/checkpoints) need trusted storage. Python type allowlists constrain decoding while adding migration cost. | Store versioned operation references outside Agnara. On resume, reject incompatible state and reestablish current authority. |
| [Pydantic AI 2.85.0](https://pypi.org/project/pydantic-ai/2.85.0/) | [Deferred tools](https://pydantic.dev/docs/ai/tools-toolsets/deferred-tools/) separate approval requests from externally produced results. Matching requires conversational state. | Correlate by call ID. Accept one terminal result and check rejection, duplicate completion and a malformed deferred result. |
| [CrewAI 1.15.56](https://pypi.org/project/crewai/1.15.56/) | [Flow listeners](https://docs.crewai.com/v1.15.56/en/concepts/flows) can fan out work. This release requires Python `>=3.10,<3.14`, outside Agnara's range. | Use HTTP from a separate interpreter. Race two listeners for the same operation and verify durable deduplication. Measure the process boundary. |
| [Semantic Kernel 1.48.0](https://pypi.org/project/semantic-kernel/1.48.0/) | [Plugins](https://learn.microsoft.com/en-us/semantic-kernel/concepts/plugins/) can be native or imported through OpenAPI or MCP. Multiple aliases can complicate tool selection. | Import one projection at a time. Compare authorized operation sets, required fields, selection mistakes and prompt size before combining catalogs. |

A model can propose an operation. The host must supply authenticated identity
and independently verifiable [confirmation evidence](../../CONFIRMATION.md).
A conversation ID, a tool call ID or an agent role can correlate records.
None grants authority. Where a client needs a transport outside the
[MCP conformance boundary](../../MCP_CONFORMANCE.md), record the missing
bridge as a feasibility result.

## Distributed execution and recovery

A queue, compute pool, workflow engine and event broker solve different
problems. Choose the smallest external boundary that can meet the recovery
objective. [Direct idempotency](../../API_DESIGN.md#direct-idempotency)
has a process-local example. Restart safety needs its own evidence.

| Project and Python package | Upstream evidence and trade-off | Proposed test or decision |
| --- | --- | --- |
| [Temporal 1.38.0](https://pypi.org/project/temporalio/1.38.0/) with [server 1.33.0](https://github.com/temporalio/temporal/releases/tag/v1.33.0) | [Deterministic workflows](https://docs.temporal.io/develop/python) coordinate [activities](https://docs.temporal.io/activity-definition) whose completion can be lost before recording. | Perform effects in activities. Replay a recorded workflow and separately retry after worker loss. Verify one committed effect for a stable operation key. |
| [Ray 2.61.0](https://pypi.org/project/ray/2.61.0/) | [Async and threaded actors](https://docs.ray.io/en/latest/core/actors/async-api.html) expose concurrency limits. The [files](https://pypi.org/project/ray/2.61.0/#files) include CPython 3.14 wheels. No `cp315` wheel was observed. | Use an isolated compatible worker. Send plain inputs, bound in-flight work and measure queue, serialization and compute time separately against local execution. |
| [Dapr 1.19.1](https://pypi.org/project/dapr/1.19.1/) with [runtime 1.19.3](https://github.com/dapr/dapr/releases/tag/v1.19.3) | [Pub/sub](https://docs.dapr.io/developing-applications/building-blocks/pubsub/pubsub-overview/) offers at-least-once delivery, optional CloudEvents wrapping and dead letters. | Map one envelope to the [inbound event boundary](../../EVENTS_INBOUND.md). Redeliver before settlement. Verify one effect, bounded retries and a terminal disposition for invalid data. |
| [Celery 5.7.0](https://pypi.org/project/celery/5.7.0/) | [Acknowledgement timing](https://docs.celeryq.dev/en/stable/userguide/tasks.html) changes delivery behavior. Even late acknowledgement has worker-loss exceptions. | Let the worker own retry and acknowledgement. Test early and late modes with the same broker. Record lost jobs, duplicate attempts and committed effects separately. |

## A comparison that could change the decision

1. **Establish equivalence.** Use a synthetic reservation with a typed quantity,
   explicit receipt, one write permission and a counted resource. Compare an
   Agnara application with a FastAPI and FastMCP application whose business
   function, policy and validation are shared wherever possible. Give each
   team the same trusted identity fixture, input limits and error requirements.
   Run direct Python, HTTP and MCP through their supported entry points.
   Keep in-process and network measurements separate.
2. **Change one rule.** A previously authorized viewer lists the operation.
   Tighten the required permission, rebuild each application and retry with the
   old identity and a fresh authorized identity. Include a denied second tenant,
   malformed input and cancellation after the handler enters. Keep wire-specific
   errors and compare normalized outcomes. Extend the existing
   [discovery checks](../../../tests/integration/test_surface_agreement.py)
   with observed invocation effects and ordered cleanup.
3. **Score correctness before cost.** Require zero unauthorized resource
   acquisitions, handler entries and writes, no leaked tasks, and one receipt
   per successful operation. Record semantic mismatches, files edited, distinct
   policy declarations, human corrections and elapsed time to pass. Use the
   [official FastAPI skill](https://fastapi.tiangolo.com/ai-development/) as
   a separate assisted baseline, with the same task and token budget.
4. **Test the recovery boundary independently.** If the use case needs durable
   recovery, interrupt a worker immediately after a synthetic commit and before
   acknowledgement. Preserve the scoped operation key and input fingerprint.
   Observe the committed row from another process, check current authorization
   on retry and count deliveries, effects and time to a terminal outcome.
   Assign retries to one layer and cap total attempts.
5. **Act on the result.** If both implementations retain policy parity with
   comparable effort, prefer a documented embedding recipe for existing web
   applications. Consider an optional integration only when repeated tests
   expose a recurring gap across applications. Require a separate design review
   for any new shared execution semantics. Publish the exact lockfiles,
   fixtures, commit, outcomes and limitations alongside the result.
