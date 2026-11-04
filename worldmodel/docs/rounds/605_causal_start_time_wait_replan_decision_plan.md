# Round 605 plan: causal start-time wait/replan decision gate

Status: preregistered before implementation

## Objective

Turn moving-environment prediction into an embodied decision rather than a passive
rejection. Generate declared start-time counterfactuals for the same dynamically
feasible path, evaluate each against the same moving-obstacle hypotheses and
uncertainty lineage, and recommend `EXECUTE_NOW`, `WAIT_THEN_EXECUTE`, or `REPLAN`.

## Mathematical contract

For start delay $\delta_k\ge0$, evaluate the synchronized path
$q_k(t)=q(t-\delta_k)$ over $[t_0+\delta_k,t_0+\delta_k+T]$. A schedule is admissible
only if every predecessor physics, geometry, acceleration, effort, horizon, and moving-
obstacle tube gate remains proven. Among admissible schedules minimize

$$
J_k=J_{\mathrm{path}}+w_{\mathrm{wait}}\delta_k+w_{\mathrm{risk}}R_k,
$$

with declared nonnegative weights and deterministic tolerance-set tie breaking. No
admissible schedule yields `REPLAN`; unresolved evidence never becomes a wait action.

## Acceptance gates

1. ABI v250 C17 layout, strict build, install, metadata, and header parity.
2. Recompute and identity-bind ABI v244--v249 and all schedule hypotheses.
3. A moving crossing that blocks immediate execution but clears later selects a
   positive-delay `WAIT_THEN_EXECUTE` counterfactual.
4. A clear immediate path selects `EXECUTE_NOW`; no safe schedule selects `REPLAN`.
5. Uncertainty-only overlap across all schedules abstains/replans with unresolved
   evidence explicitly distinguished from proven collision.
6. Delay cost and risk margin affect ranking only through the declared equation;
   global tolerance and physical secondary semantics remain deterministic.
7. Increasing wait penalty cannot cause selection of a longer delay when the
   admissible set and risk terms are unchanged.
8. Schedule permutation, uniform time-origin translation, obstacle permutation,
   path refinement, and common rigid-frame transforms preserve the physical choice.
9. Prediction horizon covers every delayed completion; stale epochs, duplicate
   delays, negative/nonfinite weights, inactive data, and lineage mismatch refuse.
10. Deterministic replay, immutability, pointer-independent identity, deep alias,
    atomic refusal, installed C17 consumption, focused regression, metadata, and
    progress validation pass.
11. Claims remain false for autonomous execution, feedback reaction after start,
    perception completeness, calibrated agent behavior, certified safety, hardware,
    deployment, runtime, and execution authorization.

## Claim boundary

A recommendation will be a model-relative schedule proposal over declared start-time
counterfactuals. It will not execute, command a robot to wait, guarantee that moving
entities follow their hypotheses, replace online feedback, or authorize deployment.
