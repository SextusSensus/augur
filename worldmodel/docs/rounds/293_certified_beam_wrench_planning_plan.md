# Round 293 preregistration: certified beam wrench planning

## Planner

Given a finite wrench-action library, horizon `H`, and beam width `B`, expand
each retained plan by every action, propagate the full temporal physical state,
update contact points from persistent body-local anchors, carry predicted gaps
and elastoplastic memory, reject uncertified branches, and retain the `B`
lowest-cost deterministic prefixes.

Work is bounded by `A + (H-1)BA` simulated edges rather than uncontrolled `A^H`
enumeration. The score accumulates target tracking, effort, and contact impulse,
with an explicit terminal target term. Ties break lexicographically by action
identity sequence.

## Evidence

Compare with exhaustive enumeration on a small horizon where the beam contains
all branches. Then demonstrate bounded expansion on a longer horizon, target
preference, action-library order invariance, world-frame covariance,
counterfactual isolation, unsafe/uncertified branch pruning, replay, and
nongranting authority.

## Boundary

Plans are proposals only. Passing does not establish optimality for narrow
beams, robust uncertainty propagation, closed-loop stability, actuator command
translation, deadlines, or hardware execution.
