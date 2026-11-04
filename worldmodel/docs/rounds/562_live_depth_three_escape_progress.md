# Round 562 live depth-three plateau escape: progress

Status: sealed  
ABI: v225  
Date: 2026-08-16

## Implemented boundary

ABI v225 accepts and byte-replays the complete ABI v224 request/certificate lineage.
It runs only when ABI v224 has stopped on a verified joint one-step/depth-two plateau
and at least three leaf slots remain. It enumerates every representable ordered
three-midpoint sequence, including splits of children created by either earlier
split, while retaining all unchanged leaves in every global maximum.

Ranking is deterministic by final maximum, net reduction, second and first
intermediate maxima, then the registered identities of all three splits. The
certificate separately closes valid/invalid counts at every level and requires exact
reproduction of both intermediate bounds and the final bound before applying a
strictly positive triple. Budget, precondition, no-representable-triple, zero-net,
and applied outcomes remain distinct.

## Sealed evidence

- The positive prismatic construction begins at a fully verified ABI v224 plateau of
  `2.0773012124702852`. All 192 valid ordered triples are evaluated; the selected
  triple exactly reaches `2.0772816537965308`, a reduction of
  `0.000019558673754360711`, and increases the leaf count from two to five.
- The symmetric construction evaluates 192 valid triples and remains exactly flat at
  `1.6000000000000056`, correctly stopping on zero net reduction.
- Insufficient budget is terminal without pretending a search occurred. A valid but
  non-plateau ABI v224 lineage is rejected atomically.
- Fixed serial, branched, and mixed systems and twenty generated prismatic/revolute
  systems are classified without outcome filtering; eligible joint plateaus enter
  triple search and non-plateaus remain explicit precondition-absent outcomes.
- Repeat certificates are byte-identical. Stale identity, reserved field, direct
  output alias, and deep registry-lineage alias failures preserve outputs and inputs.
- Windows MSVC: 268/268 tests pass.
- Linux Ubuntu 24.04/GCC 13.3: 269/269 tests pass.
- Focused ASan+UBSan with leak detection and halt-on-error: 2/2 tests pass.
- Independent installed-SDK consumers and metadata report ABI v225 on both systems.
- All 224 installed public headers match source on both systems.
- ABI v225 header SHA-256:
  `C44AE5E4E1AF015A5C2FDCB614FA80A39966D7CAF8A5663EAA61455190EDD8DE`.

Optimality beyond depth three, arbitrary-horizon convergence, universal policy
dominance, exact reachable sets, real-world containment, calibration, feedback,
collision freedom, hardware approval, safety, deployment, runtime activity, and
execution authority remain false.
