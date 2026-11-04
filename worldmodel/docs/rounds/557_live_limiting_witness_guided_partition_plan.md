# Round 557 live limiting-witness-guided partition: preregistered plan

Status: preregistered  
ABI: v220

## Objective

Add a deterministic best-first refinement policy that spends the next state-space
split on a leaf currently attaining the global actuator upper bound, then chooses the
largest scaled representable coordinate inside that leaf. Compare its finite-budget
trajectory with ABI v218's geometry-first policy without assuming either partition is
an exact reachable set.

## Required gates

1. Consume and byte-replay ABI v218 and ABI v219 source evidence before refinement.
2. Select the greatest leaf actuator ratio, then limiting actuator/joint identity,
   leaf identity, scaled coordinate width, joint id, position before velocity, as a
   fully specified deterministic order.
3. Bisect only at a representable midpoint and preserve a closed, complete cover of
   the ABI v213 source state box.
4. Evaluate every new leaf through ABI v217 and the shared ABI v215 actuator kernel;
   aggregate exposure once over the final union.
5. Publish the selected parent leaf, joint, coordinate kind, midpoint, pre-split
   limiting ratio, and post-split global ratio for every refinement.
6. Compare equal budgets against ABI v218 and report improvement, equality, or
   regression honestly; do not assert universal dominance from selected examples.
7. Include the Round 556 temporary-plateau case and test whether targeting the
   controlling cohort reaches the later improvement with fewer leaves.
8. Cover generated prismatic, revolute, serial, branched, and mixed systems, including
   ties and limiting-witness changes.
9. Pass warning-clean Windows/Linux, installed C consumer, metadata, public-header
   parity, deterministic, atomic-failure, ASan, and UBSan gates.
10. Keep exact reachability, exact convergence, full correlation, real containment,
    calibration, feedback, collision, hardware, safety, deployment, runtime, and
    execution authority false.

## Falsification conditions

The round fails if a non-limiting leaf wins without the registered tie order, a split
opens a cover gap, exposure is advanced per leaf, an equal-budget regression is
hidden, or a selected benchmark is generalized into universal policy superiority.

## Claim boundary

Passing will establish a deterministic finite-budget heuristic that directs compute
toward the currently limiting declared-model cohort. It will not prove optimal
partitioning, exact convergence, or safe action on a real robot.
