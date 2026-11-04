# Round 221 Plan: Adaptive Residual-Pilot Forecasting

Keep Round 220's frozen structural policy, disjoint calibration seeds, 95% order
statistic, and unopened evaluation role. Replace the fixed pilot with checkpoints
`40, 80, 160, 320` sweeps executed as one cumulative solve. At each checkpoint,
estimate contraction over the latter half of all observed residuals. Stop at the
first finite forecast or convergence; otherwise return an unsupported-progress
abstention after 320 sweeps. Every pilot term counts against the deadline.

Fit work-ratio quantiles on the same disjoint calibration role using the selected
checkpoint per case. Freeze per-regime factors before opening the 60-case/family
evaluation role. Require finite calibration quantiles, deterministic checkpoint
selection, at least 90% family support, at least 90% evaluation coverage and exact
95% lower bound at least 0.80 in every regime, optimism upper bound at most 0.20,
median inflation below 10x, less pilot work than full solve whenever forecasting
stops early, fail-closed optimistic misses, exact accounting, and nongranting state.

Adaptive waiting trades early-decision latency for identifiability of contraction.
It is not optional unmetered computation, a universal convergence certificate,
exact conditional conformal coverage, a wall-clock deadline, frictional-contact
evidence, simulator transfer, or hardware authority.
