# Round 553 live partitioned-state actuator feasibility: sealed progress

Status: sealed  
ABI: v216  
Date: 2026-08-16

## Result

ABI v216 replaces ABI v215's single global effort--velocity Cartesian product with a
finite union of same-state-cell evaluations. It deterministically splits the widest
dimensionless position or velocity coordinate at its validated nominal value. Every
closed child therefore remains inside the source box, retains the nominal state, and
the children cover their parent without gaps.

For every cell, ABI v216 reconstructs the acceleration interval from the same ABI
v207 affine law, invokes the sealed ABI v214 state-and-parameter interval dynamics
evaluator, and then invokes ABI v215 on only that cell's effort and velocity ranges.
The complete parameter/load box is retained in every cell. Peak exposure is aggregated
over the union and advanced once per timestamp rather than once per cell.

## Verification

- The original ABI v215 certificate is independently replayed byte-for-byte before
  refinement. Its ABI v214, v213, v211, v209, v208, uncertainty-manifest, and actuator-
  registry identities are revalidated by the sealed child calls.
- ABI v207 witnesses are joined by entity and target-channel identity. Their affine
  gains reproduce the original ABI v213 acceleration interval exactly before any split.
- Budgets one through four form a nested one-joint cover and have nonincreasing worst
  ratios within the registered eight-ULP outward-replay allowance. Unsplittable domains
  stop before a larger requested budget without inventing cells.
- Five hundred generated affine-state problems contain 400 prismatic and 100 revolute
  cases. Two cells per problem are checked at 17 points each: 17,000 direct physical
  acceleration and inverse-dynamics effort samples are contained by their published
  cell enclosures. A further 16,500 velocity-grid points verify source-domain coverage.
- Fixed serial, branched, and mixed revolute/prismatic trees exercise multi-joint
  lineage and deterministic normalized tie-breaking.
- A constructed anti-correlated effort--velocity case is rejected by ABI v215's global
  rectangle but accepted by the ABI v216 same-cell union.
- Stale witness identity, malformed or infinite scales, excessive budgets, aliases,
  and invalid input fail atomically. Repeated certificates are byte-identical,
  including under AddressSanitizer and UndefinedBehaviorSanitizer.

## Platform and packaging evidence

- Windows MSVC: 250/250 tests pass warning-clean.
- Linux Ubuntu 24.04/GCC 13.3 Release: 251/251 tests pass warning-clean.
- Focused ASan+UBSan: 2/2 ABI v216 tests pass with leak detection and halt-on-error.
- Independent installed-SDK consumers and metadata report ABI v216 on both platforms.
- All 215 installed public headers match source on both platforms.
- Public header SHA-256:
  `FE4B5415D3506436896A40C06EBBC1388396808FE414064635C278EE424B39CD`.

## Preserved boundary

The nominal-star partition recovers only dependence represented by membership in a
finite state cell. It still boxes effort and velocity independently inside each cell,
retains a full independent parameter/load box per cell, and cannot split a coordinate
again after its nominal becomes a boundary. It is therefore neither a tight reachable
set nor full correlation preservation. Real state/parameter containment, physical
parameter realizability, statistical coverage, calibration, closed-loop tracking,
collision freedom, hardware approval, safety, deployment, and execution authority
remain unproved and false.
