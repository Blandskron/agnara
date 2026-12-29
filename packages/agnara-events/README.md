# agnara-events

`agnara-events` provides Agnara's provisional inbound CloudEvents 1.0
structured-mode adapter and opt-in AsyncAPI 3.1.0 / JSON Schema Draft-07
projection ([ADR 0101](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/docs/adr/0101-initial-inbound-event-projection.md),
[ADR 0103](https://github.com/Blandskron/agnara/blob/main/docs/rfc/0011-event-initial-projection.md#provisional-surface)).

```bash
pip install "agnara-events==1.1.0"
```

All 19 exports in `agnara_events` are classified `provisional` in
`docs/public-api.json` and may change before promotion. The package depends only
on the synchronized `agnara` kernel and Python's standard library; broker SDKs,
connections and retry topologies remain host-owned behind `Delivery` and
`DeliverySource`.

See the [inbound events guide](https://github.com/Blandskron/agnara/blob/main/docs/EVENTS_INBOUND.md),
[public API policy](https://github.com/Blandskron/agnara/blob/main/docs/PUBLIC_API.md) and
[maturity matrix](https://github.com/Blandskron/agnara/blob/main/docs/MATURITY.md).
