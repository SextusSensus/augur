# Round 556 live partition-refinement convergence audit: preregistered plan

Status: preregistered  
ABI: v219

## Objective

Audit an ordered sequence of ABI v218 partition budgets as one refinement trajectory.
Publish whether the worst actuator bound is monotone within registered rounding,
whether robust feasibility stabilizes, which leaf and coordinate continue to dominate,
and whether a declared practical tolerance has been reached. This is a finite
resolution and stability witness, not proof of convergence to the exact reachable set.

## Required gates

1. Consume and byte-replay a complete sequence of independently valid ABI v218
   certificates with strictly increasing requested budgets and common source lineage.
2. Require nested deterministic split lineage; unrelated partitions may not be
   presented as one refinement path.
3. Publish per-step worst ratio, absolute and relative improvement, limiting witnesses,
   leaf count, maximum depth, verdict, and stop reason.
4. Check nonincreasing worst ratios within the same eight-ULP allowance registered by
   ABI v218 and reject unexplained regressions.
5. Distinguish budget exhaustion, representable unsplittability, zero contribution,
   tolerance attainment, and verdict stability without conflating them.
6. Define practical convergence only as a caller-declared finite tolerance sustained
   for a preregistered number of consecutive refinement steps.
7. Include adversarial plateaus where one split does not change the global maximum,
   later cohort refinement improves it, and premature convergence must be rejected.
8. Compare generated trajectories for prismatic, revolute, serial, branched, and mixed
   trees and include both stable-feasible and stable-infeasible endpoints.
9. Pass warning-clean Windows/Linux, installed C consumer, metadata, public-header
   parity, deterministic, atomic-failure, ASan, and UBSan gates.
10. Keep exact convergence, exact reachability, full correlation, real containment,
    statistical coverage, calibration, feedback, collision, hardware, safety,
    deployment, runtime, and execution authority false.

## Falsification conditions

The round fails if unrelated partitions join, a material bound regression is accepted,
a one-step plateau is called convergence, a verdict change is hidden, or a finite
tolerance certificate is represented as mathematical exactness or permission to act.

## Claim boundary

Passing will establish deterministic finite-budget refinement behavior and an honest
practical stopping witness for the declared boxes. It will not prove the boxes describe
the real world or that infinite refinement reaches an exact physical reachable set.
