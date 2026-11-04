# Round 556 live partition-refinement convergence audit: sealed progress

Status: sealed  
ABI: v219  
Date: 2026-08-16

## Result

ABI v219 consumes an ordered trajectory of complete ABI v218 requests and
certificates. It independently replays every certificate byte-for-byte, requires a
common source lineage and nested deterministic covers, and then publishes the worst
actuator ratio, improvement, limiting witness, depth, verdict, and stop reason at
every budget. Material regressions beyond ABI v218's registered eight-ULP allowance
are rejected atomically.

Practical tolerance is caller-declared and requires at least two consecutive
refinement transitions. Only the trailing consecutive run is reported as attained;
an earlier plateau is cleared if a later refinement exceeds tolerance. Verdict
stability is likewise a terminal finite-trajectory property. Neither result is
represented as exact mathematical convergence.

## Verification

- A fifteen-step, independently replayed trajectory contains a one-transition
  plateau followed by a later strict improvement. The plateau is not accepted as
  practical convergence.
- Stable-feasible and stable-infeasible terminal trajectories pass independently.
- Fixed serial, branched, and mixed revolute/prismatic trajectories pass.
- Twenty generated trajectories contribute sixty independently generated ABI v218
  certificates: ten prismatic and ten revolute problems.
- Repeated audits are byte-identical. Altered ratios, duplicate budgets, an invalid
  one-step tolerance requirement, and output aliasing fail without modifying either
  output.
- Budget exhaustion, representable unsplittability, zero split contribution,
  tolerance attainment, and verdict stability have separate public fields.

## Platform and packaging evidence

- Windows MSVC: 256/256 tests pass warning-clean.
- Linux Ubuntu 24.04/GCC 13.3 container: 257/257 tests pass warning-clean.
- Focused ASan+UBSan: 2/2 ABI v219 tests pass with leak detection and
  halt-on-error.
- Independent installed-SDK consumers and metadata report ABI v219 on both
  platforms.
- All 218 installed public headers match source on both platforms.
- ABI v219 public-header SHA-256:
  `8CD09266164A55ADFD9EFEDA51F08902318F39C25476C305706BB2E14B71F8F2`.

## Preserved boundary

The result describes only the supplied finite sequence of declared-model boxes.
Exact convergence, an exact reachable set, full correlation, real-world containment,
statistical coverage, calibration, feedback, collision freedom, runtime activation,
hardware approval, safety, deployment, and execution authority remain unproved and
false.
