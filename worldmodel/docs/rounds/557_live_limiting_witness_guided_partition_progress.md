# Round 557 live limiting-witness-guided partition: sealed progress

Status: sealed  
ABI: v220  
Date: 2026-08-16

## Result

ABI v220 byte-replays equal-budget ABI v218 geometry-first evidence and its ABI v219
trajectory audit, then constructs a separate best-first midpoint cover. Before every
split it evaluates all current leaves through ABI v217 and the private ABI v215
actuator kernel, selects a leaf attaining the global actuator upper bound, and chooses
the largest scaled representable coordinate inside that leaf. The complete split
trace records parent, children, actuator, joint, coordinate, midpoint, and pre/post
global bounds.

Equal-budget results are classified exactly as improved, equal, or regressed. No
universal dominance or partition optimality flag is asserted.

## Verification

- Every selected leaf's ratio equals the pre-split global maximum. Deterministic ties
  use limiting actuator, limiting joint, leaf identity, scaled coordinate width,
  coordinate joint, and position-before-velocity ordering.
- A 33 by 33 state grid is covered by the resulting closed midpoint leaves.
- The Round 556 temporary-plateau construction is intentionally negative: ABI v220 at
  three leaves equals ABI v218 at three leaves, while ABI v218 at four leaves strictly
  improves. Refining one co-limiting cohort cannot remove the other cohort's bound.
- Twenty generated equal-budget trajectories use budgets three through five: ten
  prismatic and ten revolute. All twenty are equal to ABI v218; none is represented as
  evidence of policy superiority.
- Fixed serial, branched, and mixed revolute/prismatic trees pass.
- Repeated certificates are byte-identical. Stale geometry identity, stale
  convergence identity, reserved data, excessive budget, and output aliasing fail
  atomically.

## Platform and packaging evidence

- Windows MSVC: 258/258 tests pass warning-clean.
- Linux Ubuntu 24.04/GCC 13.3 container: 259/259 tests pass warning-clean.
- Focused ASan+UBSan: 2/2 ABI v220 tests pass with leak detection and
  halt-on-error.
- Independent installed-SDK consumers and metadata report ABI v220 on both
  platforms.
- All 219 installed public headers match source on both platforms.
- ABI v220 public-header SHA-256:
  `A5CD1C68AD4330E8FE7E3DB8E9835640C7729AEC802E2B403140A7004427218E`.

## Preserved boundary

Best-first selection is a deterministic finite compute-allocation heuristic. The
sealed evidence does not establish that it dominates geometry-first splitting, is an
optimal partitioner, converges exactly, captures full correlation, contains the real
robot, or supplies calibration, feedback, collision, hardware, safety, deployment,
runtime, or execution authority.
