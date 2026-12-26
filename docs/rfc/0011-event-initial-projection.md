# RFC 0011 — Initial event projection boundary

- Status: Partly answered
- Date: 2026-10-28
- Tracking: GitHub Issues #691 and #770
- [Original options, sources and evaluation plan](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/rfc/0011-event-initial-projection.md)

[ADR 0101](../adr/0101-initial-inbound-event-projection.md) settles the inbound
CloudEvents profile. [ADR 0103](../adr/0103-events-provisional-public-surface.md)
describes the provisional exports. Use the [inbound guide](../EVENTS_INBOUND.md)
for settlement, authentication, limits and AsyncAPI, and the
[broker experiment](../../experiments/events/README.md) for live delivery evidence.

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
