# Round 147 Plan: Reserved Off-Grid Transition Validation

Date: 2026-08-09  
Status: preregistered after freezing Round 146 and before generation

## Objective

Generate the previously reserved frictions `{0.1775,0.2075,0.2275}` only after
the Round 146 checkpoint is frozen, then test transition prediction and bounded
uncertainty without fitting, calibration, threshold selection, or model repair.

## Sealed population

- Frictions: `{0.1775,0.2075,0.2275}`.
- Solver iterations: `{50,150,300}` crossed with cone friction `{off,on}`.
- Reuse the frozen 15-program, 12-geometry, two-reflection-sign factorial and
  retain complete ten-step causal traces.
- Expected size: 6,480 programs and 64,800 transitions.
- Materialize twice in independent fresh simulator processes and require exact
  byte identity before loading any transition into evaluation.

## Frozen evaluation

- Use the exact Round 146 checkpoint, causal encoder, contact threshold,
  noninteraction certificate, and uncertainty radii without modification.
- Report displacement/velocity/impulse RMSE, contact precision/recall/Brier,
  marginal and joint coverage, interval width, certificate behavior, friction,
  solver/cone group, program phase, and contact regime.
- Compare against constant-motion/no-impulse and the fit-prevalence contact
  baseline frozen in Round 146.
- Evaluation targets may be read only after population and model hashes match
  preregistered lineage. No result may change the evaluated checkpoint.

## Frozen gates

- exact immutable Round 146 checkpoint/evidence and Round 147 generator lineage;
- complete 6,480-program/64,800-transition sealed factorial and initialization
  acknowledgements;
- exact independent byte reproduction;
- exact transition contract and finite physical records;
- exact certified zero target/predicted impulse;
- exact prediction and interval reflection equivariance;
- minimum marginal coordinate coverage at least `0.90` overall and `0.85` in
  every solver/cone/friction group;
- finite radii within the already frozen Round 146 bounds;
- lower displacement and velocity vector RMSE than constant motion and contact
  Brier no worse than the frozen fit-prevalence baseline;
- zero training, calibration, selection, goal, controller, or recursive-rollout
  executions.

Passing Round 147 authorizes one-step off-grid transition inference only. It
does not yet authorize recursive rollout, task planning, robot control, or
hardware deployment.

