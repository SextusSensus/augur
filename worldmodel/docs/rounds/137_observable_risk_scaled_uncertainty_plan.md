# Round 137 Plan: Observable Risk-Scaled Equivariant Uncertainty

Date: 2026-08-09  
Status: preregistered before implementation

## Hypothesis

The remaining coverage failure reflects continuous contact/friction risk that
program labels cannot express. A positive scale predicted from observable,
reflection-invariant state and planned-action features can normalize residuals
before conformal calibration and transfer across unseen friction values without
knowing the simulator solver.

## Strict source split

- Source scale-fit frictions: `0.10`, `0.55`, `1.10`.
- Source conformal-calibration frictions: `0.30`, `0.80`.
- Sealed transfer frictions remain `0.20`, `0.65`, `0.95`.
- All six solver settings, geometries, reflected velocities, and fifteen
  programs remain present within each role.
- Scale fitting cannot read calibration or transfer targets. Conformal radii
  cannot read transfer targets.

## Inference features

Use only reflection-invariant quantities available before execution:

- point-predicted longitudinal displacement, absolute lateral displacement,
  speed norm, and predicted cumulative impulse;
- longitudinal action sum, absolute lateral action sum, action energy, number of
  active actions, and number of direction changes;
- the existing reflection-invariant episode physics latent;
- relative longitudinal gap and absolute lateral offset.

No solver identifier, friction label, goal, reward, realized contact, target, or
future sensor field may enter the scale model.

## Model and calibration

Fit nonnegative log-scale regressions for displacement, velocity, and impulse
absolute residual magnitude on source-fit rows only. Couple x/y and vx/vy scale
heads to preserve reflection. Apply finite floors chosen on source fit, then
calibrate one finite-sample quantile of residual/scale on the disjoint source-
calibration role. The Round 131 point prediction remains unchanged.

## Frozen authorities

- exact point and interval-set reflection;
- source-calibration minimum coordinate coverage `>=0.90`;
- sealed pooled transfer minimum coordinate coverage `>=0.90`;
- worst-solver transfer minimum coordinate coverage `>=0.85`;
- finite widths within Round 136's preregistered physical maxima;
- coverage and width by solver, friction, program, and observable risk decile;
- exact role isolation, fail-closed schemas, and child-process reproduction.

Failure must localize whether scale misses cone-off formulation or unseen
friction interpolation. It must not be repaired by solver-conditioned inference
or transfer-derived inflation.
