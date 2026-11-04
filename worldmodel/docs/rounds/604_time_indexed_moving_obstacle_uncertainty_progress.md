# Round 604 time-indexed moving-obstacle uncertainty: sealed progress

Status: sealed on 2026-08-17  
ABI: v249  
Package version: 2.8.0

ABI v249 composes the dynamically feasible ABI v248 robot path with synchronized
constant-velocity sphere hypotheses. Each temporal cell combines the existing swept
robot-link cover with obstacle translation, physical radius, required clearance,
initial uncertainty, and linearly growing uncertainty. Strict positive tube separation
is `SAFE`; an exact nominal midpoint capsule intersection is `COLLISION`; conservative
overlap without that witness is `UNRESOLVED` and abstains.

The nominal moving obstacle remains separated and the 2-second grasp is recommended.
A moving sphere crossing the robot path at 10.890625 seconds, strictly between path
nodes, is detected as collision. A nominally separated object with an overlapping
uncertainty tube abstains rather than being mislabeled safe or colliding.

## Verification

- Strict Windows MSVC `/W4 /WX /permissive-` build passes.
- ABI v249 layout, integration, and invariance tests: 3/3 passed.
- Focused ABI v244--v249 chain: 16/16 passed.
- Positive separation, between-node moving collision, uncertainty-only overlap,
  clearance/uncertainty monotonicity, and all-invalid abstention pass.
- Time-origin translation, obstacle permutation, nine/17-node path refinement, and
  common rigid-frame rotation preserve decisions.
- Stale observation time, insufficient horizon, duplicate/inactive entities, invalid
  semantic identity, deterministic replay, immutability, deep alias, and atomic
  refusal pass.
- The Windows harness stack reserve was raised to 8 MiB; five consecutive current
  test reruns pass after this infrastructure correction.
- Isolated installed-package C17 consumer builds and exits successfully.
- All 248 installed public headers are byte-identical to source.
- ABI v249 header SHA-256:
  `8C5715B1B4C766112EA7C66A0043E5FEE8516EF1D5A84E084E8B98747FD259FD`.
- Package metadata is valid JSON and reports version 2.8.0 and ABI v249.

Score change: persistent environment state 65% -> 69% (+0.40 weighted), multi-object,
contact, and agent dynamics 50% -> 55% (+0.50), goal-conditioned planning/policy
94% -> 95% (+0.08), independent safety supervisor 33% -> 38% (+0.25), and end-to-end
benchmarks 72% -> 75% (+0.12). Overall moves from 67.34% to **68.69%** (public
shorthand 69%). Actual training remains 2%; the formal 60% training milestone remains
uncertified.

The positive claim applies only to declared, synchronized constant-velocity sphere
hypotheses and uncertainty tubes over a finite horizon. It does not prove perception
completeness, motion-model calibration, human intent, adversarial behavior coverage,
feedback stability, realtime safety, hardware, deployment, runtime, or execution.
