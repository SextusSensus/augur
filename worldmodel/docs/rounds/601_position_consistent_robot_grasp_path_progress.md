# Round 601 position-consistent robot grasp path: sealed progress

Status: sealed on 2026-08-17  
ABI: v246  
Package version: 2.5.0

ABI v246 composes the physically viable and sampled-velocity-feasible alternatives
with the native product-of-exponentials forward-kinematics engine. For every path
node it independently recomputes the end-effector transform from the declared robot
chain and joint coordinates, checks joint limits, and compares the transform to the
generated quintic rigid-grasp target. Across each of eight base intervals it also
compares the joint-position secant to the ABI v245 midpoint velocity witness.

The nominal serial prismatic-plus-revolute robot has zero pose error and maximum
midpoint/secant mismatch `0.00254` under the declared `0.01` tolerance. Only the
2-second candidate survives physical, sampled-velocity, and path consistency gates,
so it remains selected. A nine-node path and its consistent seventeen-node refinement
produce the same choice; corrupting only an inserted node produces abstention.

## Verification

- Strict Windows MSVC `/W4 /WX /permissive-` build passes.
- ABI v246 layout, integration, and branch-exclusion tests: 3/3 passed.
- Focused ABI v239--v246 chain: 17/17 passed.
- Native FK pose, joint limits, translation/rotation mismatch, midpoint/secant
  consistency, position discontinuity, $2\pi$ disconnected branch, wrap ambiguity,
  singular midpoint, nine/17-node refinement, and all-invalid abstention pass.
- Joint-column permutation and common 90-degree world rotation preserve selection.
- Global-cost tolerance plus utilization/dissipation/priority ranking remains
  order-independent after path filtering.
- Deterministic pointer-independent replay, nested semantic identities, unused data,
  nonfinite/invalid limits, deep aliasing, immutability, and atomic refusal pass.
- Isolated installed-package C17 consumer builds and exits successfully.
- All 245 installed public headers are byte-identical to source.
- ABI v246 header SHA-256:
  `189B60DC55A8F79A75C372D606DEF0BE2178381B2911C0FE68A97E2380877C4E`.

Score change: robot physics reasoning 74% -> 75% (+0.12 weighted),
goal-conditioned planning/policy 88% -> 90% (+0.16), embodiment adapters 50% ->
55% (+0.25), and end-to-end benchmarks 61% -> 64% (+0.12). Overall moves from
64.82% to **65.47%** (public shorthand 65%). Actual training remains 2%; the formal
60% training milestone remains uncertified.

This certificate proves a declared sampled position-consistent kinematic witness. It
does not prove collision-free interpolation between nodes, acceleration or torque
feasibility, robustness to uncertain state/model parameters, feedback tracking,
perception, real calibration, safety, hardware, deployment, runtime, or execution.
