# Round 110 Plan: Whole-System Causal Ablation

Date preregistered: 2026-08-09  
Status: composed ablation protocol frozen; no fit or external audit evaluated

Round 110 changes no data, features, hyperparameters, objectives, or thresholds.
It reuses the exact Round 109 pre-physics factorial generator, four
ridge/absolute-weight candidates, contact-time residual, and whole-friction
folds.

For every fold and candidate, train three complete prediction systems:

1. full: state-conditioned quantity baseline with mechanism-selected velocity
   and impulse heads, plus state/mechanism contact-time correction;
2. no state: no-state base and mechanism component predictors composed with the
   same Round 101 output mask, plus a no-state correction trained against that
   ablated baseline;
3. no mechanism: one state-conditioned, no-mechanism absolute predictor for all
   quantities, plus a no-mechanism correction trained against that baseline.

The ablated correction targets are recomputed from their own upstream baseline.
Paired error is measured on each system's final composed terminal predictions,
not on correction residuals alone. Folds, penalties, training rows, and output
targets are matched.

Candidate feasibility and ordering retain the exact Round 109 gates. The
untouched split is opened once after a feasible source candidate freezes. An
empty feasible set rejects. Passing remains limited to the zero-velocity,
pre-physics, controlled-state planar slice.
