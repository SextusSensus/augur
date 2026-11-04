# Round 295 preregistration: scenario-robust wrench planning

## Uncertainty model

Accept an explicit finite scenario set. Each scenario declares mass, inertia,
environment wrench, stiffness, friction, initial gap offset, and probability
weight. All scenarios start from the same observed world and execute the same
action sequence.

## Robust beam

At every edge, propagate every scenario through certified temporal physics. If
any scenario abstains, prune the shared action branch. Accumulate each scenario's
tracking, effort, and contact cost. Rank beam prefixes by worst-case cumulative
cost plus an explicit coefficient times probability-weighted mean cost.

The edge-scenario work is bounded by
`S * sum_{d=0}^{H-1} A min(B,A^d)`, not `S A^H`. Scenario and action input order
must not change results.

## Boundary

Scenario robustness is only as valid as the supplied uncertainty set and
weights. Passing does not prove distributional robustness outside that set,
closed-loop stability, calibrated real-world uncertainty, or execution authority.
