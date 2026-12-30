# Architecture Decision Records

Each number identifies one record. Keep new decisions in individual files.
Never reuse a number, including those in the historical tables below.
[Numbering checks](../../tests/architecture/test_decision_record_numbering.py)
cover local files and permanent Git links.

The following local records explicitly declare `Accepted`: [ADR 0073],
[ADR 0092], [ADR 0093], [ADR 0094] and [ADR 0095]. The table below preserves
the other accepted decisions and links their full texts. Moving a decision
to the table leaves its authority unchanged. See [maturity](../MATURITY.md)
for implementation status.

## Vocabulary

| Status | Meaning |
| --- | --- |
| `Proposed` | Written; status does not itself prove implementation or acceptance. |
| `Accepted` | Decided; the codebase is expected to comply. |
| `Superseded by ADR NNNN` | Replaced by a named decision. |
| `Rejected` | Considered and declined. |

An ADR records a technical or governance decision. An open question belongs
in an RFC. Current repository documentation describes the current framework;
use Git history, tags or GitHub Releases for historical reconstruction.

Numbered records retain context from the time of a decision. Read their
answering or superseding records and [maturity](../MATURITY.md) for current
behavior, and use runnable guides for application syntax.

See [architecture](../../ARCHITECTURE.md) and the
[RFC index](../rfc/README.md), including links to answered proposals in Git.

## Consolidated accepted decisions

Open the numbered link for the full rationale, constraints, alternatives and
amendments. The fixed revision also works with the offline command below.

| Decision | Contract |
| --- | --- |
| [ADR 0023](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/docs/adr/0023-structured-execution-telemetry-hooks.md) | Execution telemetry hooks stay optional and protocol-neutral. Hosts own exporters and trace context. See [telemetry](../TELEMETRY.md). |
| [ADR 0068](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/docs/adr/0068-interoperability-release-ownership.md) | Release review verifies discovery, invocation, errors, schema and authorization through public adapters. Separate supported contracts from [pinned fixtures](../INTEROPERABILITY.md). |
| [ADR 0069](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/docs/adr/0069-distribution-version-identity-and-core-constraint.md) | Keep all distributions on one version with exact core pins. A version range needs cross-version evidence and a new decision. |
| [ADR 0084](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/docs/adr/0084-core-streaming-contract.md) | The consumer owns [stream lifetime](../DIRECT_STREAMING.md). Preserve cancellation, backpressure, terminal outcomes and cleanup. |
| [ADR 0085](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/docs/adr/0085-http-sse-streaming-projection.md) | Project server-to-client streams through [HTTP SSE](../HTTP_COMPOSITION.md). Keep event framing and disconnect handling in the adapter. |
| [ADR 0086](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/docs/adr/0086-declared-output-contract.md) | Declare output contracts for complete results and stream items. Validate before projection. See [schemas](../SCHEMA_CONTRACTS.md). |
| [ADR 0087](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/docs/adr/0087-execution-identity.md) | The runtime generates opaque execution identity. Keep it distinct from invocation, retry and idempotency identifiers. |
| [ADR 0088](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/docs/adr/0088-execution-identity-adapter-bridges.md) | HTTP and MCP may correlate executions but caller-controlled identifiers cannot choose execution identity or grant authority. |
| [ADR 0089](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/docs/adr/0089-pluggable-idempotency-storage.md) | Keep claim, completion, expiry and stale-owner rejection behind the idempotency store contract. See [persistence](../SQLITE_PERSISTENCE.md). |
| [ADR 0091](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/docs/adr/0091-operational-idempotency-runtime.md) | Use explicit idempotency for direct complete-result invocation only. Preserve policy checks. HTTP and MCP request IDs cannot select records. |
| [ADR 0101](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/docs/adr/0101-initial-inbound-event-projection.md) | [Inbound events](../EVENTS_INBOUND.md) project declared capabilities. Hosts own broker delivery, principal authentication, acknowledgements and retries. |
| [ADR 0102](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/docs/adr/0102-durable-execution-ownership.md) | Applications own durable recovery. Keep worker leases, replay and crash recovery outside the kernel. Revisit only with new workload evidence. |
| [ADR 0104](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/docs/adr/0104-initial-websocket-streaming-projection.md) | [WebSocket](../HTTP_COMPOSITION.md#websocket-example) is an experimental server-stream projection. Bidirectional messaging requires separate review. |

## Proposed records retained locally

[ADR 0105](0105-direct-idempotency-publication.md) extends direct idempotency
when a handler succeeds but publication cannot be confirmed.

Read [documentation providers](0018-replaceable-documentation-providers.md)
and [frozen values](0020-reliable-frozen-slotted-value-types.md) before
changing those boundaries. The [telemetry guide](../TELEMETRY.md) covers trace
context. The [A2A](../rfc/0010-a2a-initial-projection.md) and
[Events](../rfc/0011-event-initial-projection.md) records preserve wire,
lifecycle and compatibility constraints alongside the remaining questions.

## Historical proposals by topic

To read a full proposal offline in a clone with history, take the revision
and path after `/blob/` in its link and join them with `:`. For example,

```console
git show 985d1d92851bdd45e3fe61a5cc1c9816e912661b:docs/adr/0002-capability-first.md
```

All entries below had status **Proposed**. Each number opens the original
text, rationale, alternatives and evidence at a fixed Git revision. The
summaries identify the question each proposal addressed. Follow the current
guide for supported behavior and the accepted records for governing decisions.

### [Kernel and execution](../../ARCHITECTURE.md)

| Original | Scope |
| --- | --- |
| [ADR 0001](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0001-python-314-baseline.md) | Python 3.14 as the minimum interpreter. |
| [ADR 0002](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0002-capability-first.md) | A capability as the unit of business behavior across transports. |
| [ADR 0003](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0003-transport-neutral-core.md) | Adapter dependencies point toward the protocol-neutral kernel. |
| [ADR 0004](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0004-schema-ports.md) | Schema and validation ports isolate model-library dependencies. |
| [ADR 0005](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0005-startup-compilation.md) | Compile signatures, dependency graphs and policies before invocation. |
| [ADR 0007](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0007-no-llm-core.md) | Model clients belong in applications or adapters. |
| [ADR 0008](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0008-security-metadata.md) | Scopes, risk, effects and confirmation metadata cannot grant authority. |
| [ADR 0009](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0009-observability-boundary.md) | Separate capability telemetry from transport instrumentation. |
| [ADR 0010](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0010-protocol-version-pinning.md) | Pin protocol revisions and make compatibility claims explicit. |
| [ADR 0022](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0022-canonical-invocation-results.md) | Represent completed calls as success or canonical failure. |
| [ADR 0024](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0024-confirmation-requirements.md) | Separate confirmation requirements, host interaction and evidence. |
| [ADR 0025](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0025-compiled-input-validation-order.md) | Compile input schemas and evaluate policy before validation and effects. |

### [HTTP dispatch and binding](../HTTP_COMPOSITION.md)

| Original | Scope |
| --- | --- |
| [ADR 0006](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0006-asgi-first.md) | Use ASGI for server interoperability. |
| [ADR 0026](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0026-explicit-http-request-binding.md) | Bind each HTTP input to an explicit source. |
| [ADR 0027](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0027-deterministic-http-success-responses.md) | Project successful values and empty results deterministically. |
| [ADR 0028](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0028-rfc-9457-failure-mapping.md) | Map canonical failure codes to RFC 9457 problems exhaustively. |
| [ADR 0029](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0029-asgi-lifespan-bridge.md) | Enter and exit host-owned resources through the ASGI lifespan. |
| [ADR 0030](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0030-transport-level-http-problems.md) | Distinguish binding failures from capability failures and disconnects. |
| [ADR 0031](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0031-compiled-http-exposures-and-dispatch.md) | Compile method, path, execution plan and bindings before dispatch. |
| [ADR 0034](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0034-compiled-http-surface-routes.md) | Compile static surface routes with collision checks. |
| [ADR 0041](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0041-direct-asgi-http-baseline.md) | Retain direct ASGI dispatch based on comparative measurements. |
| [ADR 0070](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0070-unified-exposure-model.md) | Declare exposures at the composition root. |
| [ADR 0071](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0071-public-http-composition-api.md) | Compose the HTTP surface through the public adapter API. |
| [ADR 0072](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0072-http-request-surface-scope.md) | Separate supported request bindings from middleware responsibilities. |
| [ADR 0075](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0075-http-json-dataclass-materialization.md) | Materialize dataclass inputs from JSON bodies through the runtime. |
| [ADR 0077](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0077-cross-surface-schema-policy-and-failure-consistency.md) | Keep JSON materialization, policy ordering and failures consistent across adapters. |

### [OpenAPI and documentation providers](../REFERENCE_RESEARCH.md)

| Original | Scope |
| --- | --- |
| [ADR 0032](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0032-deterministic-openapi-projection.md) | Project OpenAPI from compiled HTTP exposures. |
| [ADR 0033](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0033-documentation-provider-contract.md) | Give replaceable UI providers a bounded rendering contract. |
| [ADR 0035](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0035-independent-http-publication-selection.md) | Select schema publication and human interfaces independently. |
| [ADR 0036](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0036-pinned-swagger-ui-providers.md) | Pin Swagger UI assets for local and opt-in CDN delivery. |
| [ADR 0037](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0037-pinned-redoc-providers.md) | Apply the same delivery choices to ReDoc. |
| [ADR 0038](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0038-pinned-scalar-provider-and-documentation-default.md) | Add Scalar and define the default documentation provider. |
| [ADR 0039](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0039-documentation-browser-conformance.md) | Verify provider behavior in real browsers with Playwright. |
| [ADR 0040](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0040-enforced-documentation-asset-policy.md) | Enforce asset pinning, integrity and content security policy. |
| [ADR 0090](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0090-public-http-documentation-composition.md) | Expose documentation composition through the HTTP package. |
| [ADR 0097](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0097-http-openapi-output-schemas.md) | Derive response schemas from declared complete-result outputs. |

### [MCP invocation](../MCP_TOOLS.md)

| Original | Scope |
| --- | --- |
| [ADR 0042](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0042-mcp-task-and-multi-round-trip-boundary.md) | Distinguish multi-round-trip requests from optional task extensions. |
| [ADR 0043](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0043-mcp-canonical-result-projection.md) | Project canonical results and failures into MCP tool results. |
| [ADR 0044](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0044-mcp-tool-invocation-dispatch.md) | Dispatch registered tools through compiled invocation plans. |

### [Discovery and inspection](../CLI_SPEC.md#filtered-capability-discovery)

| Original | Scope |
| --- | --- |
| [ADR 0045](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0045-protocol-neutral-introspection-snapshot.md) | Represent compiled metadata as immutable protocol-neutral snapshots. |
| [ADR 0046](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0046-discovery-visibility-and-redaction.md) | Apply principal visibility and redaction before serialization. |
| [ADR 0047](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0047-cli-inspect-command.md) | Inspect a composition from the command line. |
| [ADR 0048](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0048-cli-single-discovery-path.md) | Use one filtered discovery path across CLI commands. |
| [ADR 0049](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0049-http-discovery-endpoint.md) | Serve filtered discovery through the HTTP adapter. |
| [ADR 0050](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0050-cli-openapi-export.md) | Export the composed OpenAPI document without reconstructing it. |
| [ADR 0051](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0051-generated-agent-context.md) | Generate agent context from filtered introspection. |
| [ADR 0052](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0052-read-only-explorer-shell.md) | Render a read-only Explorer without client-side execution. |
| [ADR 0053](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0053-llms-txt-documentation-index.md) | Build static documentation indexes separately from runtime discovery. |

### [Telemetry](../TELEMETRY.md)

| Original | Scope |
| --- | --- |
| [ADR 0054](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0054-opentelemetry-metrics-bridge.md) | Bridge lifecycle hooks to OpenTelemetry metrics with host-owned SDK configuration. |
| [ADR 0055](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0055-capability-invocation-spans.md) | Identify capability spans using core lifecycle events. |
| [ADR 0057](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0057-semantic-convention-compatibility.md) | Adopt error.type while keeping framework-specific attributes distinct. |
| [ADR 0058](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0058-no-op-telemetry-cost.md) | Skip observer-only work when a compiled plan has no hooks. |

### [Applications and generators](../SCAFFOLDING.md)

| Original | Scope |
| --- | --- |
| [ADR 0011](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0011-apps-are-bounded-contexts.md) | Define each application around a bounded context. |
| [ADR 0012](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0012-modular-hexagonal-default.md) | Default to modular hexagonal application structure. |
| [ADR 0013](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0013-scaffolding-profiles-are-aliases.md) | Use profiles to select adapters without creating runtime subclasses. |
| [ADR 0014](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0014-explicit-project-manifest.md) | Record project intent in agnara.toml. |
| [ADR 0059](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0059-project-manifest-format.md) | Keep manifest declarations separate from Python composition. |
| [ADR 0060](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0060-project-generation.md) | Plan generation before applying changes or reporting a dry run. |
| [ADR 0061](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0061-modular-hexagonal-app-template.md) | Generate runnable domain, application and adapter layers. |
| [ADR 0062](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0062-architecture-selection-and-the-minimal-template.md) | Keep minimal and modular templates consistent with the manifest. |
| [ADR 0063](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0063-generated-inbound-adapters-do-not-import-a-transport.md) | Generated inbound adapters depend on the application layer. |
| [ADR 0064](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0064-a-profile-is-a-starting-point-that-with-extends.md) | Extend a starting profile with additional adapter selections. |
| [ADR 0065](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0065-an-app-owns-its-capability-namespace.md) | Give each application ownership of its capability namespace. |
| [ADR 0066](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0066-cross-app-public-contracts.md) | Publish explicit cross-application Python contracts. |
| [ADR 0096](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0096-static-cli-doctor.md) | Check interpreter, installation and manifest statically with agnara doctor. |

### [Distribution and API governance](../PUBLIC_API.md)

| Original | Scope |
| --- | --- |
| [ADR 0017](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0017-distribution-and-import-names.md) | Separate distribution names from Python import packages. |
| [ADR 0067](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0067-explicit-public-api-stability.md) | Inventory supported exports and stability in public-api.json. |
| [ADR 0074](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0074-complete-core-public-module-governance.md) | Include public core submodules in API governance. |
| [ADR 0076](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0076-workspace-wide-public-api-governance.md) | Extend the manifest and import checks to all distributions. |

### [Contribution and publication](../../GIT_WORKFLOW.md)

| Original | Scope |
| --- | --- |
| [ADR 0015](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0015-agentic-git-governance.md) | Link development branches and pull requests to Issues. |
| [ADR 0016](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0016-independent-agent-review.md) | Independent review model. ADR 0092 governs maintainer review today. |
| [ADR 0019](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0019-ai-agent-attribution.md) | Historical attribution model replaced by ADR 0092. |
| [ADR 0079](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0079-sequenced-publication-and-publish-readiness.md) | Separate repository readiness from sequenced registry publication. |
| [ADR 0082](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/adr/0082-dispatch-driven-release-with-the-tag-as-a-consequence.md) | Dispatch publication from a reviewed commit and tag after success. |

### Adapter boundaries

| Original | Scope |
| --- | --- |
| [ADR 0056](https://github.com/Blandskron/agnara/blob/a1ce6e17e4f010cd007fd72dfc35ccec37518e0a/docs/adr/0056-transport-span-linking.md) | Host-owned trace context and the MCP SDK security amendment. |
| [ADR 0098](https://github.com/Blandskron/agnara/blob/a1ce6e17e4f010cd007fd72dfc35ccec37518e0a/docs/adr/0098-a2a-complete-result-projection.md) | Complete-result A2A wire contract and failure projection. |
| [ADR 0099](https://github.com/Blandskron/agnara/blob/a1ce6e17e4f010cd007fd72dfc35ccec37518e0a/docs/adr/0099-a2a-provisional-public-surface.md) | Provisional A2A exports and dependency constraints. |
| [ADR 0100](https://github.com/Blandskron/agnara/blob/a1ce6e17e4f010cd007fd72dfc35ccec37518e0a/docs/adr/0100-opt-in-host-disconnect-cancellation.md) | Opt-in A2A disconnect handling and bounded receive ownership. |
| [ADR 0103](https://github.com/Blandskron/agnara/blob/a1ce6e17e4f010cd007fd72dfc35ccec37518e0a/docs/adr/0103-events-provisional-public-surface.md) | Provisional Events API and compatibility review. |

[ADR 0073]: 0073-reviewed-distribution-publication-set.md
[ADR 0092]: 0092-agent-authorship-and-human-review.md
[ADR 0093]: 0093-nested-capability-invocation-contract.md
[ADR 0094]: 0094-framework-neutral-embedding-contract.md
[ADR 0095]: 0095-synchronized-releases-and-curated-changelog.md
