# Round 175 — Held-Out Causal Abstraction Calibration

## Outcome

Thresholds were selected using twelve calibration tasks and frozen before a
different ten-task held-out artifact was evaluated. The selected policy uses
4 cm position, 5 cm/s velocity, unit persistence, and 0.1 risk-retention
thresholds. It reduces twelve branches to three per task, a 75% compression,
while preserving the oracle action and retaining every safety-critical branch.

The held-out population contains both regimes in which the conservative action
is optimal and regimes in which the more aggressive action is optimal. Maximum
held-out regret is zero and action agreement is 100%. Raising the risk-retention
threshold to 0.5 merges all ten hazards, changes decisions, and violates the
preregistered regret bound. This ablation shows that safety preservation is an
active constraint on compression.

## Limits

The tasks and branch summaries are analytical. Threshold selection is empirical
only with respect to this constructed population. No learned representation,
real stochastic trajectory, simulator deployment, or hardware authority is
established.

Evidence: `data/round-175-heldout-causal-abstraction-calibration.json`.
