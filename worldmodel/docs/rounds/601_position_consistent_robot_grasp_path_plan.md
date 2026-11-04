# Round 601 plan: position-consistent robot grasp path

Status: preregistered before implementation

## Objective

Extend ABI v245 sampled velocity feasibility into a single position-consistent robot
joint path for each generated rigid-grasp candidate. The layer will verify declared
joint configurations and forward-kinematic grasp poses at all endpoints and dynamic
midpoints, enforce joint-position bounds and branch continuity, and independently
reconstruct finite-difference velocities before a candidate may remain recommended.

## Mathematical contract

For candidate $k$, let $q_{k,j}$ be the declared joint configuration at ordered time
$t_{k,j}$. A valid witness must satisfy

$$
q_{\min}\le q_{k,j}\le q_{\max},
$$

and its independently supplied forward-kinematic transform
$T_g(q_{k,j})\in SE(3)$ must match the generated rigid-grasp target transform within
declared translation and rotation tolerances. Consecutive configurations must obey

$$
\frac{q_{k,j+1}-q_{k,j}}{t_{k,j+1}-t_{k,j}}
\in[\dot q_{\min},\dot q_{\max}],
$$

with declared wrap semantics for revolute coordinates. The midpoint velocity
witnesses from ABI v245 are checked for consistency with the same branch rather than
treated as unrelated per-sample solutions.

## Acceptance gates

1. ABI v246 C17 layout, strict build, install, metadata, and public-header parity.
2. Exact identity binding for v244 generation, v245 velocity certificate, robot,
   embodiment, kinematic model, frames, candidate, sample, and configuration.
3. Analytic prismatic, revolute, coupled, and redundant fixtures reproduce known
   forward kinematics and finite-difference velocities.
4. Position-limit violation, disconnected IK branch, pose mismatch, rotation mismatch,
   wrap ambiguity, velocity inconsistency, and singular branch transition exclude the
   affected candidate with the first exact witness.
5. A slower position-consistent candidate may replace a faster sampled-velocity-
   feasible candidate; if none remain, the result abstains.
6. Joint permutation and common rigid-frame transformation preserve admissibility and
   the final choice.
7. Refining a valid path by inserting consistent samples preserves validity; inserting
   an inconsistent sample cannot preserve validity.
8. Deterministic replay, pointer-independent identity, immutability, nonfinite and
   unused-data refusal, reserved-field refusal, deep-alias refusal, and atomic outputs.
9. Focused predecessor/current regression and progress validation pass.
10. Claims remain false for acceleration, effort, collision freedom, feedback,
    perception, real calibration, safety, hardware, deployment, and execution.

## Claim boundary

A positive result will establish only a declared, sampled, position-consistent
kinematic witness within explicit pose, joint-position, and finite-difference velocity
tolerances. It will not establish collision-free continuous interpolation, dynamic
trackability, torque feasibility, robustness to state uncertainty, real-world
calibration, or permission to execute.
