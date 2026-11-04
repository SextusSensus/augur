# Round 600 plan: robot grasp-trajectory velocity realizability

Status: preregistered before implementation

## Objective

Join an accepted ABI v244 generated object trajectory to a declared robot embodiment
and determine, at every synthesis sample, whether robot joint velocities can realize
the rigid-grasp spatial velocity. This is the first embodiment-specific gate after
object-reference generation. It must either certify velocity-level feasibility for a
candidate or preserve an explicit limiting witness and abstain.

## Mathematical contract

For candidate duration $T_k$ and midpoint $\tau_j$, reconstruct

$$
v_{o,j}=\Delta x\,\dot s(\tau_j),\qquad
\omega_{o,j}=\theta\hat u\,\dot s(\tau_j).
$$

For a declared grasp-point offset $r_j$ from the object reference point, the rigid
grasp requires

$$
v_{g,j}=v_{o,j}+\omega_{o,j}\times r_j.
$$

With the caller-supplied geometric Jacobian $J_j\in\mathbb R^{6\times n}$ and joint
velocity bounds $\underline{\dot q}\le\dot q\le\overline{\dot q}$, feasibility is

$$
J_j\dot q=\begin{bmatrix}v_{g,j}\\\omega_{o,j}\end{bmatrix},qquad
\underline{\dot q}\le\dot q\le\overline{\dot q}.
$$

The implementation will use a deterministic bounded linear-feasibility procedure,
verify its residual independently, and report the first infeasible sample plus the
limiting joint or task-space residual. No least-squares approximation may be labeled
feasible merely because its error is small; tolerances are explicit inputs.

## Acceptance gates

1. C17 ABI layout and installed-package consumer pass under strict warnings.
2. Input and nested v244 identities, world frame, robot, embodiment, candidate,
   sample, and Jacobian identities are recomputed and bound.
3. Analytic one-, two-, and redundant-joint fixtures reproduce known solutions.
4. Infeasible direction, rank loss, saturated bound, and zero-width bound fixtures
   preserve exact failure witnesses and cannot produce a recommendation.
5. A robot capable of only the slower generated candidate excludes faster candidates
   before final recommendation; all-infeasible embodiments abstain.
6. Joint permutation and common rigid-frame rotation preserve feasibility and the
   selected physical alternative.
7. Tightening a velocity bound cannot turn an infeasible sample feasible; relaxing
   it cannot turn a feasible sample infeasible, apart from declared tolerance edges.
8. Deterministic replay, immutability, finite-value checks, reserved-field refusal,
   deep alias refusal, and atomic output semantics pass.
9. Focused predecessor/current regression, public-header parity, package metadata,
   and progress validation pass.
10. Output explicitly denies position-path feasibility, acceleration/effort
    feasibility, singularity avoidance beyond sampled Jacobians, collision freedom,
    feedback tracking, perception, safety, hardware, deployment, and execution.

## Claim boundary

A positive certificate will mean only that declared sampled Jacobians admit joint
velocities within declared bounds for the generated rigid-grasp twist. It will not
prove a continuous inverse-kinematic path, joint-position consistency between
samples, acceleration or torque feasibility, collision freedom, real calibration,
closed-loop tracking, or authority to move hardware. Later layers must compose those
independent requirements rather than broadening this claim.
