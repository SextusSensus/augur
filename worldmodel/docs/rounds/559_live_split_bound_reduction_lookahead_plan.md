# Round 559 live split-bound-reduction lookahead: preregistered plan

Status: preregistered  
ABI: v222

## Objective

Replace proxy-only split selection with a finite one-step counterfactual audit. For
every current leaf and every representable position or velocity midpoint, evaluate the
two-child replacement through the shared physical path, compute the resulting global
actuator bound, and select the candidate with the greatest actual finite-step bound
reduction under a deterministic order.

## Required gates

1. Consume and byte-replay complete ABI v218 through ABI v221 source evidence.
2. Enumerate every representable leaf/joint/position-or-velocity midpoint candidate;
   publish the enumerated, valid, invalid, tied-best, and selected counts.
3. Evaluate both children through ABI v217 and the shared ABI v215 actuator kernel,
   while retaining all unchanged leaf results in the counterfactual global maximum.
4. Rank by smallest post-split global ratio, then greatest exact reduction, leaf id,
   coordinate joint id, and position before velocity.
5. Publish every selected candidate's pre-bound, counterfactual post-bound, realized
   post-bound, and whether the predicted reduction was exactly reproduced.
6. Stop distinctly on budget, no representable candidate, or zero actual reduction;
   never call zero reduction mathematical convergence.
7. Re-run the registered plateau and report whether one-step lookahead avoids splits
   that cannot change the current global maximum.
8. Compare equal budgets across generated prismatic, revolute, serial, branched, and
   mixed systems without filtering improved, equal, or regressed outcomes.
9. Pass warning-clean Windows/Linux, installed C consumer, metadata, public-header
   parity, deterministic, atomic-failure, ASan, and UBSan gates.
10. Keep multi-step optimality, universal dominance, exact convergence, exact
    reachability, full correlation, real containment, calibration, feedback,
    collision, hardware, safety, deployment, runtime, and execution authority false.

## Falsification conditions

The round fails if a valid candidate is omitted, unchanged leaves are excluded from a
counterfactual maximum, the selected prediction differs from the realized split, a
zero-reduction step is represented as convergence, or comparison outcomes are
filtered.

## Claim boundary

Passing will establish exhaustive one-step selection over the finite registered
midpoint candidate set. It will not establish globally optimal multi-step refinement
or permission to execute on hardware.
