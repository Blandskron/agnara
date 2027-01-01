# Consuming inbound CloudEvents 1.0 deliveries

The provisional exports in [ADR 0103](rfc/0011-event-initial-projection.md#provisional-surface)
implement the inbound CloudEvents 1.0 structured-mode profile decided in
[ADR 0101](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/docs/adr/0101-initial-inbound-event-projection.md). Broker transport
libraries stay outside `agnara-events`; the host implements `Delivery` and
`DeliverySource`.

## Run the example

With Python >=3.14, from the repository root:

```bash
uv sync --locked
uv run python examples/events_inbound.py
```

The complete [source](../examples/events_inbound.py) uses an in-memory delivery
source and standard-library types only. The output lines are:

```text
asyncapi: 3.1.0
surfaces: 1
success: acknowledge
conflict: reject
invalid_input: reject
type_mismatch: reject
internal_failure: release
cancelled: release
```

Followed by the ordered resource lifecycle trace ending with `ledger.close`,
`delivery.release`, and `container.close`. The intentional handler failure also
emits a redacted operator warning on standard error; private diagnostic text
never appears in `ConsumerDiagnostic`.

## Declare once and bind a host-verified principal

At composition, `declare_inbound_event` binds a registered capability to a
logical `subscription_id`, exact CloudEvents `type`, host-verified `Principal`,
and optional logical `public_address` (without URL schemes or credentials).
Subscriptions require a complete result. In the current checkout,
`compile_inbound_event` raises `EventsDefinitionError` if the handler
streams, requires confirmation or requests a `CapabilityInvoker`.
This check runs before the consumer reads a delivery.
`compile_event_surface` emits the ADR 0070 surface record for a valid binding.

Producer attributes, headers, and extension fields cannot select a capability,
principal, tenant, or injected dependency. Decoded `data` passes to the
compiled plan with a fresh `ExecutionContext`, `materialize_json`, and a
monotonic `attempt_seconds` deadline.

## Envelope bounds and settlement table

`consume_inbound_events` decodes structured `application/cloudevents+json`
objects (`specversion == "1.0"`, `65,536`-byte limit before UTF-8 decode,
nesting depth `32`, no duplicate keys, no non-finite numbers, no `data_base64`,
and no batches) and maps every canonical outcome:

- `Success` -> `acknowledge` (return value discarded)
- Malformed envelope, `type_mismatch`, `invalid_input`, `unauthenticated`,
  `forbidden`, `interaction_required`, `not_found`, `conflict` -> `reject`
- `rate_limited`, `unavailable`, `timeout`, `internal_failure`, or unfinished
  delivery cancelled on shutdown -> `release`

If settlement fails, consumption stops immediately and raises
`SettlementUncertaintyError` with redacted correlation metadata.

### Delivery media type

The current checkout compares the delivery's media type without regard to
ASCII case. It accepts `application/cloudevents+json` alone or with one
`charset=utf-8` parameter. For example, `Application/CloudEvents+JSON` and
`application/cloudevents+json; Charset="UTF-8"` both work. A different
charset, a repeated parameter or any other parameter produces
`unsupported_content_type` and `reject` before invocation. The CloudEvents
attribute `datacontenttype` inside the body must still be absent or exactly
`application/json`.

### Diagnostics and shutdown

In the current checkout, `consume_inbound_events` returns a tuple of the
latest 256 diagnostics in delivery order by default. Set `diagnostic_limit`
to an integer from zero to `sys.maxsize` to change the limit. Zero returns
an empty tuple.
For a complete stream, pass a synchronous `on_diagnostic` callback. It
receives each record after successful settlement, even with a zero limit.
The host owns any storage the callback uses. A long-running host should
forward records to a bounded sink.

Set `stop_event` and await the consumer before closing the broker connection
and then the container. A stop requested before the first receive leaves
queued deliveries with the source. The consumer calls `stop_receiving()`
and joins any outstanding receive. If that receive hands back a delivery
before invocation starts, even during shutdown or cancellation, the
consumer requests `release` once and records `stopped_before_entry`.
The handler does not run.

An invocation already in progress has `shutdown_seconds` to finish. Its
result follows the table above. On expiry, the consumer cancels and joins
the invocation before releasing the delivery and recording `cancelled`.
Caller cancellation propagates after cleanup, so use the callback to
observe settlements when no tuple returns. A failed release never produces
a success record. If cancellation coincides with that failure, the
`CancelledError` carries the `SettlementUncertaintyError` as its cause.
Treat settlement uncertainty as a channel failure and allow for redelivery.
Set timeouts on the host's broker operations. The shutdown budget covers
the invocation, and cleanup waits for settlement before returning.

## Opt-in AsyncAPI 3.1.0 projection

`project_asyncapi` filters out private exposures (`public_address=None` or
`is_visible(...) == False`) before translating remaining input schemas into
JSON Schema Draft-07 (`application/schema+json;version=draft-07`). Protected DI
parameters and server URLs are omitted. Note that Draft-07 accepts lexically
integral floats such as `2.0` as `integer`, whereas strict Python runtime
validation rejects `2.0` as `invalid_input`.

## Verification and limits

```bash
uv run python -m pytest tests/events tests/docs/test_events_inbound_example.py
uv run python -m pytest tests/release/test_integrated_dogfooding.py
uv run python scripts/check_public_imports.py examples/events_inbound.py docs/EVENTS_INBOUND.md
```

The installed-artifact gate builds all seven candidate wheels, installs them
outside the checkout, copies the exact example, and runs the
[consumer](../tests/reference_apps/events_guide.py) under Python `-I`.
For a live RabbitMQ 4.2.5 / `aio-pika` 9.6.1 round-trip fixture using Docker,
see [broker reproduction instructions](REFERENCE_RESEARCH.md#event-broker-probe). Exports
stay `provisional` and maturity stays `EXPERIMENTAL`; event publishing, binary
mode, batches, streaming handlers, and per-producer dynamic principals remain
outside this profile.
