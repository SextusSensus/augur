# Round 600 robot grasp-trajectory velocity realizability: sealed progress

Status: sealed on 2026-08-17  
ABI: v245  
Package version: 2.4.0

ABI v245 joins the generated physical alternatives from ABI v244 to a specific
declared robot and embodiment. At each of eight samples it reconstructs the rigid
grasp-point twist

$$
v_g=v_o+\omega_o\times r,
$$

then exhaustively tests bounded active sets for

$$
J\dot q=[v_g;\omega_o],\qquad \dot q_{\min}\le\dot q\le\dot q_{\max}.
$$

Every proposed joint-velocity witness is independently reconstructed through the
Jacobian and must meet the declared six-axis residual tolerance. Physically invalid
or robot-velocity-infeasible candidates cannot win. The nominal object-only layer
prefers `0.316227766016838` seconds, but the registered embodiment can realize only
the `2` second alternative; ABI v245 therefore selects `2` seconds. Tighter bounds
make every candidate infeasible and produce abstention with a nonzero task-space
residual witness.

## Verification

- Strict Windows MSVC `/W4 /WX /permissive-` build passes.
- ABI v245 layout and integration tests: 2/2 passed.
- Focused ABI v239--v245 chain: 14/14 passed.
- One-, two-, and redundant three-joint fixtures pass.
- Rank loss, saturation, all-infeasible abstention, exact residual witness, bound
  monotonicity, joint permutation, and common rigid rotation pass.
- Deterministic replay passes after excluding raw pointer addresses from semantic
  identity material while retaining separate nested-artifact hashes.
- Duplicate model IDs, inactive model data, unused Jacobian columns, nonfinite
  matrices, stale nested identity, reserved fields, deep aliasing, input mutation,
  and non-atomic refusal gates pass.
- Isolated installed-package C17 consumer builds and exits successfully.
- All 244 installed public headers are byte-identical to source.
- ABI v245 header SHA-256:
  `C1A27CCAA0CF95F45E2AF9F3F6893E62D43E9EC44E80CC1A6AADEA5D5DA74592`.

Score change: robot physics reasoning 73% -> 74% (+0.12 weighted),
goal-conditioned planning/policy 86% -> 88% (+0.16), embodiment adapters 45% ->
50% (+0.25), and end-to-end benchmarks 58% -> 61% (+0.12). Overall moves from
64.17% to **64.82%** (public shorthand 65%). Actual training remains 2%; the formal
60% training milestone remains uncertified.

The result proves sampled velocity-level feasibility only for caller-supplied
Jacobians and bounds. It does not prove a continuous position-consistent inverse-
kinematic path, acceleration or torque feasibility, collision freedom, singularity
avoidance between samples, real calibration, feedback tracking, safety, hardware,
deployment, runtime, or execution authority.
