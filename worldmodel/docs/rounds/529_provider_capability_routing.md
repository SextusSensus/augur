# Round 529: provider capability negotiation and routing

## Result

**PASS on the tested local Windows configuration.** ABI v193 deterministically
filters and ranks a finite provider catalog for robot and virtual targets, selects an
exact content-addressed provider binding, and abstains instead of weakening a task.
All focused gates and **196/196** native tests pass.

## Routing contract

Each provider declares availability, quarantine, circuit, freshness, target, state,
action, memory, numerical-mode, action-mode, latency, recovery, epoch, bundle,
descriptor, and adapter capabilities. Hard requirements are evaluated before any
preference score. The finite score combines only bounded recovery and latency terms;
ties resolve by stable provider identity after canonical identity ordering.

The selected tuple binds provider, bundle, descriptor, adapter, and recovery
identities. Every unselected provider receives an explicit rejection mask or a lower
post-filter score. Reversing the input catalog preserves the semantic decision order
and selection. No compatible provider produces an explicit abstention.

## Verification

- final evidence: `data/round-529-provider-capability-routing.json`;
- robot route: provider 20 from two compatible candidates, score 3200;
- virtual route: provider 10;
- stable tie route: lower presealed identity 45;
- all ten hard rejection reasons exercised;
- selected content-addressed worker completes a real hello/infer/checkpoint/shutdown
  process smoke transcript;
- complete native suite: 196/196;
- installed external C consumer includes and reports ABI v193;
- package version: 1.93.0;
- source/installed ABI v193 header SHA-256:
  `BB3A389641BE45137121BCEA427001859465DC2FD802DB38FADFF2FE65BEA49C`.

## Claim boundary

This proves finite deterministic compatibility routing for the supplied local catalog.
It does not authenticate who published a provider, establish provider quality or
physical correctness, guarantee production availability, authorize deployment, prove
safety, transport commands, control hardware, or grant execution authority.
