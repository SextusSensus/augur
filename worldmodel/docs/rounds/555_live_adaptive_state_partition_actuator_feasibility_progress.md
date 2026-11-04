# Round 555 live adaptive-state-partition actuator feasibility: sealed progress

Status: sealed  
ABI: v218  
Date: 2026-08-16

## Result

ABI v218 replaces ABI v216's nominal-star restriction with a deterministic midpoint
partition whose leaves can be bisected repeatedly on either side of the nominal
hyperplane. Every leaf is evaluated by ABI v217 with the complete parameter/load box,
then the effort and velocity bounds from that same leaf are evaluated by the private
actuator kernel shared with ABI v215. Peak exposure is aggregated over the union and
advanced once per actuator and timestamp.

The split order uses the largest scaled normalized coordinate width, then joint id,
position before velocity, and leaf index. It stops on the requested budget,
representable unsplittability, or zero normalized split contribution. Closed children
share their midpoint boundary and cover their parent without a gap.

## Verification

- ABI v216 is replayed byte-for-byte before refinement. ABI v215's refactored result
  and summary are also compared byte-for-byte against the sealed pre-refactor Round
  553 shared library on the same request.
- Budgets one through eight form complete covers with nonincreasing worst actuator
  ratios within the registered eight-ULP allowance. Depth-three cells exclude nominal
  position or velocity without being widened back to nominal.
- A 33 by 33 source-state grid is covered by the eight-leaf partition.
- One thousand generated leaves from 250 problems contain 5,000 direct physical
  acceleration, inverse-dynamics effort, and independent actuator-ratio samples:
  800 prismatic leaves and 200 revolute leaves.
- Fixed serial, branched, and mixed revolute/prismatic trees pass.
- A constructed anti-correlated effort--velocity problem improves strictly only after
  midpoint refinement away from the nominal split.
- Stale lineage, excessive budgets, malformed reserved data, broken nested witness
  lineage, and aliases fail atomically. Repeated certificates are byte-identical.

## Platform and packaging evidence

- Windows MSVC: 254/254 tests pass warning-clean.
- Linux Ubuntu 24.04/GCC 13.3 container: 255/255 tests pass warning-clean.
- Focused ASan+UBSan: 2/2 ABI v218 tests pass with leak detection and halt-on-error.
- Independent installed-SDK consumers and metadata report ABI v218 on both platforms.
- All 217 installed public headers match source on both platforms.
- ABI v218 public-header SHA-256:
  `B15E46B898222513A22BBE63DD3B3D119522EB545C54D56048EEFA0B7DF81548`.

## Preserved boundary

The finite union is a conservative declared-model calculation. It still boxes effort
and velocity independently inside every leaf and repeats the full independent
parameter/load box. It does not prove convergence to an exact reachable set, preserve
all correlations, or establish that any source box contains the real robot.
Statistical coverage, calibration, feedback tracking, collision freedom, hardware
approval, safety, deployment, runtime, and execution authority remain unproved and
false.
