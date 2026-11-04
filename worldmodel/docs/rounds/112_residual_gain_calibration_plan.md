# Round 112 Plan: Residual Gain Calibration

Date preregistered: 2026-08-09  
Status: gain grid and gates frozen; no source selection or external audit evaluated

Reuse the exact Round 110 unweighted full/no-state/no-mechanism systems with
ridge `100`, absolute consistency weight `0.1`, prephysics factorial rows,
whole-friction folds, physical outputs, and all authority gates.

For each fold, retain the fitted absolute baseline `y0` and local correction
`r`. Form terminal prediction `y = y0 + gamma*r` for gain
`gamma in {0.5,0.75,1,1.25,1.5}`. Apply the same gamma to full and ablated
corrections. Clamp cumulative impulse nonnegative after composition. Compute
unweighted final physical pair error, whole-system dependence, physical error,
and analytic ranking.

Candidate feasibility requires physical error at most `0.50` and state/mechanism
degradation at least `10%`. Select by worst source-friction regret, aggregate
source regret, physical error, then distance from gain one and gain value. Open
interpolation only after freezing.

The runtime checkpoint wraps the goal-independent contact-time physical model
with one positive finite residual gain. No goals, costs, relevance, or oracle
data enter training or inference. Passing remains scoped to the prephysics,
zero-initial-velocity controlled-state planar slice.
