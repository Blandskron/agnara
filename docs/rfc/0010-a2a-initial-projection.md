# RFC 0010 — Initial A2A projection boundary

- Status: Partly answered
- Date: 2026-10-28
- Tracking: GitHub Issue #683
- [Original options, sources and evaluation plan](https://github.com/Blandskron/agnara/blob/985d1d92851bdd45e3fe61a5cc1c9816e912661b/docs/rfc/0010-a2a-initial-projection.md)

The provisional [complete-result service](../A2A_SERVICE.md) implements the
initial profile. See [ADR 0098](../adr/0098-a2a-complete-result-projection.md)
for the wire contract, [ADR 0099](../adr/0099-a2a-provisional-public-surface.md)
for compatibility and [ADR 0100](../adr/0100-opt-in-host-disconnect-cancellation.md)
for the opt-in host disconnect recipe. The [SDK study](../research/a2a-initial-feasibility.md)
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
