# Round 562 live depth-three plateau escape: preregistered plan

Status: preregistered  
Proposed ABI: v225

## Objective

Test whether an ABI v224 joint one-step/depth-two plateau can be escaped by a
profitable ordered sequence of exactly three representable midpoint splits. Invoke
this search only at a completely certified ABI v224 joint plateau with at least three
remaining leaf slots.

## Required gates

1. Bind and byte-replay the complete ABI v224 request and certificate.
2. Reject budget, non-plateau, incomplete-search, stale-lineage, and malformed input.
3. Enumerate every representable ordered three-split sequence from the realized
   partition, including splits of children created earlier in the same sequence.
4. Retain every unchanged leaf in intermediate and final global maxima.
5. Rank by final maximum, net reduction, intermediate maxima, then registered split
   identities; report all ties and all valid/invalid candidate counts.
6. Require exact reproduction of all three predicted intermediate/final bounds.
7. Apply only a strictly positive net three-step reduction; otherwise publish a
   bounded depth-three plateau, never convergence.
8. Include one preregistered positive escape construction and one flat construction.
9. Evaluate generated prismatic/revolute and fixed serial/branched/mixed systems
   without outcome filtering.
10. Pass deterministic, atomic, recursive-alias, Windows, Linux, sanitizer,
    installed-SDK, metadata, and public-header parity gates.

## Claim boundary

Passing would establish finite exhaustive midpoint optimality only through depth
three at an ABI v224 joint plateau. It would not establish arbitrary-horizon
optimality, convergence, universal policy dominance, reachability, real containment,
calibration, feedback, collision safety, hardware approval, deployment, or execution.
