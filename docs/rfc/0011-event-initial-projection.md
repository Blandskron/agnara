# RFC 0011 — Initial event projection boundary

- Status: Partly answered
- Date: 2026-10-28
- Tracking: GitHub Issues #691 and #770
- [Original options, sources and evaluation plan](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/rfc/0011-event-initial-projection.md)

[ADR 0101](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/docs/adr/0101-initial-inbound-event-projection.md) settles the inbound
CloudEvents profile. [ADR 0103](#provisional-surface)
describes the provisional exports. Use the [inbound guide](../EVENTS_INBOUND.md)
for settlement, authentication, limits and AsyncAPI, and the
[broker experiment](../REFERENCE_RESEARCH.md#event-broker-probe) for live delivery evidence.

## Open questions

- What separate application port and delivery guarantees would outbound
  publishing require? Who owns retries and deduplication?
- How should batch settlement, binary payloads and streaming handlers behave
  on partial failure, redelivery or cancellation?
- Which trusted broker evidence could support per-producer principals without
  accepting producer assertions as authority? See [delegation](0005-protocol-neutral-delegation.md).
- Which broker, schema and lifecycle checks must pass before promoting the
  provisional surface?

## Threat and acceptance matrix

| Boundary | Evidence required for changes |
| --- | --- |
| Dispatch | Message `type`, extensions, headers or `source` cannot select another capability; mismatches are refused without invocation. |
| Authority | Producer-asserted attributes never become the principal, tenant or confirmation evidence. Unauthorized subscription principals are refused before DI and handler effects. |
| Delivery | No acknowledgement before completion. Every outcome row is asserted, poison messages stop at the redelivery bound and shutdown releases unfinished work. |
| Duplicates | Redelivered messages are documented as reaching handlers unless an accepted dedupe decision exists; colliding producer IDs cannot suppress another producer's events where dedupe is enabled. |
| Shape and limits | Oversized, malformed, non-JSON and wrong-type messages fail before effects; integers survive decoding. |
| Redaction | Dead-lettered messages and logs carry no secret values, exception text or policy internals beyond what the producer sent. |
| Lifecycle | Bounded concurrency, joined tasks, same-loop cleanup, cancellation propagation and broker reconnect behavior are proven for the chosen client. |
| Discovery | AsyncAPI documents only served operations, filtered before serialization, with schemas valid under the declared format. |
| Packaging | Core and the base package import no broker client; sibling adapters are not dependencies. |

## Provisional surface

Proposed ADR 0103 records the compatibility boundary.

### D1 — Stability: provisional

Every `agnara_events` export is classified `provisional` in
[public-api.json](../public-api.json). A provisional name is governed,
importable and checked by the release gates like a stable one, but its signature
and behaviour may change in a minor release after a reviewed decision. It is not
part of the 1.x compatibility promise. Promotion to `stable` requires a separate
accepted ADR and wider operational evidence.

### D2 — Exports

| Name | Role |
| --- | --- |
| `declare_inbound_event`, `compile_inbound_event`, `compile_event_surface` | Declare and compile one inbound subscription and emit its ADR 0070 surface record. |
| `EventSubscriptionExposure`, `CompiledEventBinding`, `EventsDefinitionError` | Immutable exposure/binding value types and composition refusal error (`DefinitionError`). |
| `Delivery`, `DeliverySource` | Broker-neutral delivery and single-consumer source protocols implemented by the host. |
| `consume_inbound_events`, `ConsumerBudgets`, `ConsumerDiagnostic`, `SettlementAction`, `SettlementUncertaintyError` | Serial single-in-flight consumer runtime, finite budgets, redacted diagnostics and settlement uncertainty error. |
| `project_asyncapi`, `AsyncAPIInfo`, `AsyncAPIExportError` | Opt-in filtered AsyncAPI 3.1.0 / JSON Schema Draft-07 projector and safe export error. |
| `CLOUDEVENTS_JSON_CONTENT_TYPE`, `ASYNCAPI_VERSION`, `DRAFT_07_SCHEMA_FORMAT` | Exact media type and specification constants for the profile. |

### D3 — Zero broker or schema-library dependencies

`agnara-events` declares only the synchronized `agnara` version in
`pyproject.toml` and imports
only Python's standard library and public `agnara` packages. Broker SDKs,
connection management, dead-letter policies and JSON Schema validators stay in
the host or test fixtures.

### D4 — Distribution role and maturity

`agnara-events` changes role from `reserved` to `adapter` in
[distributions.json](../distributions.json). Its maturity moves from
`PLANNED` to `EXPERIMENTAL` in [MATURITY.md](../MATURITY.md), reflecting the
provisional complete-result inbound profile without claiming multi-broker
support, event publishing, streaming handlers or confirmation channels.

## Compatibility review (2026-12-10)

The maintainer chose to keep all 19 exports provisional and retain
`EXPERIMENTAL` maturity. The [inbound guide](../EVENTS_INBOUND.md) and its
installed-wheel consumer exercise the governed imports, delivery outcomes and
resource lifecycle. The [RabbitMQ fixture](../REFERENCE_RESEARCH.md#event-broker-probe)
provides single-node evidence for manual settlement, redelivery and shutdown.

Before proposing a stability ADR, run the public consumer contract against
independently implemented hosts with different delivery and settlement
semantics. Capture broker restart, reconnect, uncertain settlement and replay
behavior, and test upgrade compatibility for the public signatures, outcome
semantics and AsyncAPI output used by those hosts. Scope any stability
commitment to the behavior those runs demonstrate.
