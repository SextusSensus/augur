# Round 138 Plan: Bounded Nonlinear Conditional Uncertainty

Date: 2026-08-09  
Status: preregistered before implementation

## Hypothesis

Round 137 fails because a linear log-scale both misorders intermediate-risk
cases and extrapolates to vacuous tails. A bounded nonlinear conditional
quantile model can represent interactions among predicted motion, action
energy, geometry, and invariant latent state without encoding simulator
identity, then a disjoint conformal correction can recover marginal coverage.

## Frozen roles and inputs

- Retain scale-fit frictions `{0.10, 0.55, 1.10}`, conformal-calibration
  frictions `{0.30, 0.80}`, and sealed transfer frictions
  `{0.20, 0.65, 0.95}`.
- Retain all six solver settings, twelve geometries, two reflected signs, and
  fifteen programs.
- Use exactly the Round 137 pre-execution reflection-invariant feature schema.
- Solver identity, friction label, realized contact, target, reward, target
  state, and future observation remain forbidden inference inputs.

## Model and calibration

Fit coupled displacement, velocity, and impulse conditional absolute-residual
quantiles with a deterministic nonlinear basis and source-fit-only
cross-validation. Bound every predicted radius to finite source-fit support
limits fixed before calibration. Apply a finite-sample additive conformal
correction on the disjoint calibration role. Couple x/y and vx/vy heads and
audit reflected interval sets exactly.

Compare the selected model with the Round 137 linear scale and a constant
baseline on held-out source-fit folds. Report calibration and sealed transfer
coverage and width by solver, friction, program, contact regime, predicted-risk
decile, and source-support distance.

## Frozen authorities

- exact point, feature, and interval-set reflection;
- source-calibration minimum coordinate coverage `>=0.90`;
- sealed pooled transfer minimum coordinate coverage `>=0.90`;
- worst-solver transfer minimum coordinate coverage `>=0.85`;
- finite radii within the same physical maxima used in Rounds 136 and 137;
- exact role isolation, fail-closed schemas, immutable lineage, and
  child-process reproduction.

No threshold may be relaxed after transfer is opened. Failure must distinguish
conditional-model error from source-support shift; transfer-derived inflation
and solver-conditioned inference remain prohibited.

