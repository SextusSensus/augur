# Round 97 Plan: Factorized State-Conditioned Terminal Outcome

Date preregistered: 2026-08-09  
Status: no Round 97 fit or external audit evaluated

## Hypothesis

Current physical state and causal mechanism coordinates can predict a future
program's terminal physical quantities more reliably than a goal-entangled
scalar return. The task goal should be applied only by the exact dimensioned
objective after physical inference.

## Rows and targets

Reuse every Round 86 trajectory at depths zero through nine, without duplicating
rows by goal. This yields 3,600 source and 2,160 untouched fixed-program rows.
Add the same 600 source-only controller-induced rows used in Round 96, sampled
at depths `0,2,4,6,8`. No untouched on-policy data enters selection.

For each row predict five goal-independent quantities relative to the current
state: terminal displacement x/y in metres, terminal velocity x/y in metres per
second, and future cumulative normal impulse in newton-seconds. Inputs contain
relative robot-object geometry, current object velocity, progress, exact padded
action program, and six named causal mechanism coordinates. No goal, cost,
friction label, context identity, or oracle outcome enters inference.

## Model and audit

Fit standardized multi-output ridge models for full, no-current-state, and
no-mechanism features. Select ridge by worst whole-friction aggregate physical
error, then mean error and ridge. Physical error is the mean RMSE after scaling
displacement by 0.25 m, velocity by 1 m/s, and impulse by 1 N s.

At depth zero, reconstruct all four goal costs from predicted physical outcomes
using the exact objective. Measure normalized regret and Spearman correlation
without training on those costs.

## Gates

- exact immutable lineage and exact 3,600 source fixed, 600 source on-policy,
  and 2,160 untouched fixed rows;
- source and untouched aggregate physical error at most 0.50;
- state and mechanism ablations each worsen held-source error by at least 10%;
- reconstructed source and untouched regret at most 0.15 and untouched Spearman
  rho at least 0.40;
- finite outputs, nonnegative impulse, oracle isolation, strict refusals,
  immutable inputs, and independent-process reproducibility.

Passing authorizes physical terminal-outcome prediction and offline analytic
goal ranking on the frozen simulated trajectory distribution. It does not
authorize closed-loop execution, hardware, or deployment.
