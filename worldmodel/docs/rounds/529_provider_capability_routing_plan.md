# Round 529 preregistration: provider capability negotiation and routing

## Objective

Let a robotics or virtual-experience company register multiple independently packaged
reasoning providers and deterministically select one whose declared state, action,
memory, target, numerical, latency, and recovery capabilities satisfy a presealed task
requirement. Selection remains offline and grants no execution authority.

## Preregistered gates

1. bind ABI v192 evidence, provider catalog, task requirement, routing policy,
   toolchain, clock, and platform identities;
2. validate every provider through exact ABI, bundle, descriptor, adapter, recovery,
   and capability identities;
3. distinguish required capabilities from optional preferences;
4. eliminate unavailable, incompatible, stale, quarantined, circuit-open, or
   insufficient-recovery providers before ranking;
5. use dimensioned deterministic scoring only after hard compatibility filtering;
6. make ties resolve through a presealed stable identity order;
7. emit a complete rejection explanation for every unselected provider;
8. prove catalog permutation invariance and byte-deterministic routing receipts;
9. reject duplicate provider identity, capability contradiction, undeclared fallback,
   stale epoch, and cross-task receipt reuse;
10. abstain when no compatible provider exists rather than silently weakening the task;
11. bind one selected provider into the existing offline inference/recovery interface;
12. retain all network, device, actuator, controller, hardware, safety, deployment,
    policy, and execution prohibitions.

## Claim boundary

Passing will prove deterministic finite provider compatibility and routing for the
tested catalog. It will not prove provider quality, optimality, physical correctness,
production fleet availability, safety, deployment approval, or execution authority.
