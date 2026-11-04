# Round 219 Plan: Regime-Conditional Contact Forecasting

Round 218 rejects a global multiplier. Retain its observable CSR signature but
replace the two-sided box with preregistered one-sided upper support limits: high
coupling, spread, or degree can indicate unsupported difficulty, while a smaller
value must not be rejected merely for being below the source minimum.

Partition supported matrices without external topology labels:

1. `low_degree` when maximum graph degree is at most the midpoint between the
   separated source degree clusters;
2. otherwise split `cyclic_compliant` and `cyclic_near_rigid` at the midpoint of
   the largest source gap in normalized coupling.

Within each regime, fit `1.1` times the maximum source actual/raw remaining-work
ratio. Unknown/empty regimes fail closed. Freeze thresholds and factors before
held-out evaluation. Use a larger recovery ceiling for the near-rigid regime;
do not alter the fixed tight deadline.

Require deterministic label-free dispatch, every source assigned exactly once,
zero within-regime source forecast underestimation, easy held-out acceptance,
near-rigid tight-budget early refusal and larger-budget recovery, zero-work
unsupported refusal, no-state abstentions, bounded accepted constraints, exact
term accounting, invalid-policy refusal, and nongranting output.

This is empirical stratification over analytical graph families, not discovered
universal solver phases, a convergence theorem, calibrated probability, elapsed-
time guarantee, frictional-contact result, or hardware authority.
