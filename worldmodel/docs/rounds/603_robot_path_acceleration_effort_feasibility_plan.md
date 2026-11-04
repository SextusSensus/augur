# Round 603 plan: robot path acceleration and effort feasibility gate

Status: preregistered before implementation

## Objective

Compose ABI v247 collision-cleared robot paths with time-parameterized joint
acceleration, declared rigid-body dynamics, and actuator-effort limits. A candidate
may remain recommended only when its complete covered path is both acceleration-
trackable and effort-feasible; insufficient continuous evidence must abstain.

## Mathematical contract

For the selected joint path $q(t)$, derive velocity and acceleration consistently
from the declared trajectory law and require, for every joint $i$ and covered time,

$$
|\dot q_i(t)| \le \dot q_i^{\max}, \qquad
|\ddot q_i(t)| \le \ddot q_i^{\max}.
$$

Effort is evaluated with the declared rigid-body model,

$$
\tau(t)=M(q(t))\ddot q(t)+C(q(t),\dot q(t))\dot q(t)+g(q(t))
          +J(q(t))^T f_{\mathrm{ext}}(t),
$$

and must lie inside declared, direction-aware actuator envelopes after any explicit
derating and uncertainty margin. Continuous interval bounds, or finite adaptive
subdivision with a declared remainder bound, must prove the inequalities between
sample nodes. Budget exhaustion is unresolved, never feasible.

## Acceptance gates

1. ABI v248 C17 layout, strict build, install, metadata, and header parity.
2. Recompute and identity-bind the complete ABI v244-v247 evidence chain; no caller-
   supplied nested verdict is trusted.
3. Joint velocity and acceleration are derived from the declared time law and agree
   with independent analytic minimum-jerk references at endpoints and interior times.
4. Native inverse dynamics agrees with independent one-link gravity, inertia-only,
   and multi-link reference fixtures within declared numerical tolerances.
5. A nominal collision-free candidate passes acceleration and effort limits; shorter
   duration alternatives fail acceleration or effort and are excluded.
6. A path feasible at nodes but violating an acceleration or torque limit between
   nodes is detected by continuous bounds or refinement.
7. Insufficient remainder/refinement evidence produces unresolved abstention.
8. Tightening acceleration or effort limits cannot make a rejected path feasible;
   increasing duration preserves or improves inertial acceleration demand when all
   other declared conditions remain fixed.
9. Common rigid-frame transforms, joint/entity ordering, and valid nine-to-17-node
   refinement preserve the physical decision.
10. Candidate filtering preserves global score tolerance and physical secondary
    ranking semantics; all invalid candidates abstain.
11. Deterministic replay, immutability, finite inputs, duplicate IDs, inactive data,
    reserved fields, deep aliasing, and atomic-output refusal pass.
12. Focused predecessor/current regression, installed C17 consumer, public-header
    parity, and progress validation pass.
13. Claims remain false for unmodeled loads, uncertain identification beyond declared
    margins, feedback stability, real-time deadlines, certified safety, hardware,
    deployment, runtime, and execution authorization.

## Claim boundary

A positive certificate will establish acceleration and actuator-effort feasibility
only for the declared robot dynamics, actuator envelopes, external loads, trajectory
law, uncertainty margins, and finite covered horizon. It will not establish model
identification accuracy in the real world, controller stability, thermal endurance
beyond the declared envelope, collision completeness beyond ABI v247, safety
certification, or permission to execute on hardware.
