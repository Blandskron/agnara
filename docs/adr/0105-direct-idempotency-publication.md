# ADR 0105 — Direct idempotency after an unconfirmed write

- Status: Proposed
- Tracking: [#915](https://github.com/Blandskron/agnara/issues/915)
- Amends [ADR 0091 D2](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/docs/adr/0091-operational-idempotency-runtime.md)

## Context

A handler can finish a payment before its receipt can be encoded or the
store can acknowledge completion. A lease can expire during either operation.
Even a successful write may lose its acknowledgement. Waiting out the lease
does not tell the caller whether another charge is safe.

## Proposed decision

Keep [ADR 0089](https://github.com/Blandskron/agnara/blob/2fa09a6d6884ff3fa87427c07e2a8995e9551a03/docs/adr/0089-pluggable-idempotency-storage.md)
and its four storage operations unchanged. Direct invocation adds a
process-local exclusion for the lifetime of the shared store instance.
After authorization, confirmation, input and scope checks, reserve the
capability, principal identity and key locally before calling the store.
Compare the fingerprint separately. Hold no lock across application code
or I/O. A matching competitor can read a completed receipt through
`lookup`. Otherwise it sees the in-progress conflict. A different
fingerprint produces the existing mismatch conflict.

Release the exclusion on preflight failure, replay, refusal, handler failure
or handler cancellation. On handler success, keep it until the store confirms
publication. Encode only the validated payload. If output validation,
dependency teardown, encoding or publication
fails, is rejected or is interrupted, retain the exclusion independently of
lease and receipt expiry. A retry cannot distinguish a lost acknowledgement
from a lost receipt. The application must reconcile the effect before it
chooses a fresh key or retires the store. Confirmed results keep their
ordinary result TTL. Validate decoded payloads against the current output
contract before returning them.

## Consequences and alternatives

An unresolved selector consumes capacity. Refuse new work when full rather
than evicting an unresolved entry. Keep no receipts, exceptions, request
bodies or authorization decisions in this coordination state. The same
store instance must serve all attempts. Other processes, replacement store
instances, direct calls to the storage port and crashes require separate
application coordination. A durable guarantee needs a separate decision.

The runtime tracks only active and unresolved selectors by store object
identity under a short lock. The reference store uses its `max_entries`
limit. Other stores allow 1,024 such selectors per instance. Use a store
that supports weak references so retiring it releases the pending entries.
For a store without weak references, retaining the instance prevents object
identity reuse. An unresolved attempt then retains that instance until
process exit. Refuse new such owners once 1,024 store instances are tracked.
Applications must close their own resources when retiring a store.

A longer lease only moves the race. A marker written after an error depends
on the failing store and leaves a window during publication. Caching a
synthetic success would give callers a receipt the handler never issued.
