# Round 560 live depth-two split lookahead: progress

Status: sealed  
ABI: v223
Date: 2026-08-16

## Implemented boundary

ABI v223 accepts and byte-replays the complete ABI v222 request and certificate. It
triggers only when ABI v222 stopped on a fully enumerated zero-reduction step and at
least two leaf-budget slots remain. It then enumerates each representable first
midpoint and every representable second midpoint in the resulting partition, retaining
all unchanged leaves in both global maxima.

The public certificate separates outer candidates, inner candidates, valid ordered
pairs, invalid candidates, and tied-best pairs. Ranking uses final bound, net
reduction, intermediate bound, and the registered identities of both splits.
Predicted intermediate and final bounds must exactly reproduce realization before a
pair can be applied.

## Current evidence

- Warning-clean Windows and Linux builds pass for the ABI v223 library, C consumer,
  and shared integration harness.
- The one-slot case stops on budget without activating depth-two search.
- A symmetric construction reaches a two-leaf ABI v222 plateau and exhaustively
  evaluates 24 valid ordered pairs; all remain flat. This rules out the simpler
  hypothesis that two co-limiting children alone guarantee a profitable pair.
- The registered positive prismatic construction has original and intermediate ratio
  `1.8757592375898804`: every first split is flat. Exhaustive ordered-pair selection
  finds and exactly realizes a final ratio of `1.8469999237768551`, a strict net
  reduction of `0.028759313813025322`.
- Twenty generated systems (ten prismatic and ten revolute) are reported without
  filtering. All twenty trigger complete depth-two search and collectively enumerate
  160 valid ordered pairs; all twenty honestly stop on zero net reduction.
- Fixed serial and branched systems exhaust their depth-two candidates and remain
  flat. The fixed mixed system uses its available budget on positive ABI v222 steps,
  so ABI v223 correctly reports that the fallback precondition is absent.
- Deterministic replay and stale-identity, reserved-field, and output-alias atomic
  rejection tests pass.
- Windows MSVC: 264/264 tests pass.
- Linux Ubuntu 24.04/GCC 13.3: 265/265 tests pass.
- Focused ASan+UBSan with leak detection and halt-on-error: 2/2 tests pass.
- Independent installed-SDK consumers and metadata report ABI v223 on both systems.
- All 222 installed public headers match source on both systems.
- ABI v223 header SHA-256:
  `C2F3208FB15D21C3A1F49CA2E39EEABF8197B16CA2D637B52A537E620642CFF8`.

Depth-three optimality, universal dominance, exact convergence, exact reachability,
real containment, calibration, feedback, collision safety, hardware approval,
deployment, runtime activity, and execution authority remain false.
