# Round 558 live co-limiting-cohort partition: sealed progress

Status: sealed  
ABI: v221  
Date: 2026-08-16

## Result

ABI v221 byte-replays the complete ABI v220 certificate, which recursively replays
ABI v218 and ABI v219. At the beginning of every cohort round it freezes all leaves
within eight ULP below the exact global actuator maximum, orders them
deterministically, and splits the budget-limited prefix. Cohort size, completed and
unresolved members, pre/post limiting witnesses, and pre/post global bounds are
published explicitly.

If the remaining budget cannot complete the frozen cohort, the certificate records an
incomplete round rather than implying that the plateau was resolved.

## Verification

- The registered plateau produces an incomplete two-member cohort at a three-leaf
  budget. At four leaves the cohort is complete and reaches the known strict
  improvement over the three-leaf result.
- Every selected member lies between the frozen eight-ULP lower boundary and the
  exact pre-round maximum.
- A 33 by 33 source-state grid is covered by the closed midpoint leaves.
- Twenty generated trajectories, ten prismatic and ten revolute, use budgets four
  through six. All twenty are equal to the ABI v218 and ABI v220 equal-budget bounds;
  no favorable cases are selected or generalized.
- Fixed serial, branched, and mixed revolute/prismatic systems pass.
- Repeated certificates are byte-identical. Stale guided identity, reserved data,
  excessive budget, and output aliasing fail atomically.

## Platform and packaging evidence

- Windows MSVC: 260/260 tests pass warning-clean.
- Linux Ubuntu 24.04/GCC 13.3 container: 261/261 tests pass warning-clean.
- Focused ASan+UBSan: 2/2 ABI v221 tests pass with leak detection and
  halt-on-error.
- Independent installed-SDK consumers and metadata report ABI v221 on both
  platforms.
- All 220 installed public headers match source on both platforms.
- ABI v221 public-header SHA-256:
  `E542EB6F40027F80B3A3E096740CD747E994872D81E0CEC753773A65E07C9993`.

## Preserved boundary

Cohort completion is a finite scheduling property, not evidence of universal bound
improvement. Optimality, dominance, exact convergence, exact reachability, full
correlation, real containment, calibration, feedback, collision freedom, runtime,
hardware, safety, deployment, and execution authority remain unproved and false.
