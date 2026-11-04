# Round 604 plan: time-indexed moving-obstacle uncertainty gate

Status: preregistered before implementation

## Objective

Extend the collision- and dynamics-cleared robot path to declared moving entities.
Each obstacle carries a time-indexed motion hypothesis and a conservative uncertainty
tube. A candidate may remain recommended only when its swept robot geometry is
separated from every obstacle tube over the same physical time horizon. Ambiguous
overlap must abstain; an exact declared-trajectory intersection is collision.

## Mathematical contract

For robot link capsule $L_i(q(t))$, moving obstacle nominal geometry $O_m(t)$,
uncertainty radius $\rho_m(t)\ge0$, and clearance $c_{im}$, require

$$
\inf_{t\in[0,T]} d(L_i(q(t)),O_m(t))-ρ_m(t)-c_{im}>0.
$$

Obstacle position follows a declared time law with bounded residual, initially
constant-velocity or piecewise-linear knots. The collision cover combines robot and
obstacle displacement bounds over each temporal cell. An exact nominal intersection
is `COLLISION`; conservative tube overlap without an exact intersection is
`UNRESOLVED`; strict tube separation is `SAFE`.

## Acceptance gates

1. ABI v249 C17 layout, strict build, install, metadata, and public-header parity.
2. Recompute and identity-bind ABI v244--v248; no nested verdict is trusted.
3. Entity, environment snapshot, observation time, prediction epoch, horizon, motion
   model, and uncertainty lineage are explicit semantic inputs.
4. Static zero-velocity/zero-uncertainty trajectories reproduce ABI v247 decisions.
5. A moving sphere that crosses the robot path between both robot and obstacle nodes
   is detected; node-only separation is demonstrated insufficient.
6. A nominally separated obstacle whose uncertainty tube overlaps the robot produces
   unresolved abstention, not collision or safety.
7. A positively separated moving obstacle is certified over the complete horizon.
8. Increasing uncertainty or required clearance cannot turn rejection into safety;
   decreasing refinement cannot strengthen a claim.
9. Observation/motion-hypothesis permutation, valid nine/17-node robot refinement,
   time-origin translation, and common rigid-frame transforms preserve decisions.
10. Stale prediction epochs, horizon mismatch, unbounded/nonfinite motion, duplicate
    entity IDs, inactive storage, reserved fields, and inconsistent lineage refuse
    atomically.
11. Candidate ranking retains score-tolerance and physical secondary semantics; all
    invalid candidates abstain.
12. Focused predecessor/current regression, installed C17 consumption, package
    metadata, progress validation, deterministic replay, immutability, deep alias,
    and atomic-output tests pass.
13. Claims remain false for perception completeness, human intent, learned motion
    calibration, adversarial behavior, feedback stability, realtime deadlines,
    certified safety, hardware, deployment, runtime, and execution.

## Claim boundary

A positive certificate will establish collision separation only from the declared
moving-obstacle hypotheses and uncertainty tubes over their finite synchronized
horizon. It will not prove that every entity was perceived, that motion predictions
are calibrated or behaviorally correct, that humans will follow the hypothesis, or
that hardware execution is safe or authorized.
