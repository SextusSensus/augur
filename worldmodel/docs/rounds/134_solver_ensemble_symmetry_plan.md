# Round 134 Plan: Solver-Ensemble Symmetry Audit

Date: 2026-08-09  
Status: preregistered before implementation

## Question

Does the stable Round 133 reflection residual persist across controlled PyBullet
solver configurations, or is it specific to the current numerical contact
solver?

## Diagnostic adapter

Create a separate adapter around the immutable simulator core. It may override
only `numSolverIterations` and `enableConeFriction` when the core calls
`setPhysicsEngineParameter`; it must preserve fixed time step, deterministic
overlapping pairs, gravity, geometry, material parameters, dynamics, commands,
and initial-velocity injection. The adapter must report the effective values in
every initialization acknowledgement. It is a diagnostic substrate and must not
replace the canonical simulator.

## Frozen grid and population

- solver iterations: `50`, `150`, `300`;
- cone friction: disabled and enabled;
- deterministic overlapping pairs: `1` throughout;
- programs: `speed_ramp`, `idle_constant`, `retract_constant`;
- Round 133 frictions, geometries, reflected velocities, action mapping, timing,
  and independent-process execution.

No configuration may be selected or removed after outcomes are observed.

## Measurements

- reflection RMSE and maximum error per configuration;
- same-sign repeatability per configuration;
- per-friction and per-program reflection error;
- contact-substep, first-contact, impulse, peak-force, and penetration errors;
- correlation and sign agreement of case-level residual vectors between each
  configuration and the canonical `(150, cone-friction enabled)` baseline;
- exact adapter/core hashes, effective-setting acknowledgements, and independent
  child-process reproduction.

## Decision rule

- A residual stable in magnitude and direction across the full grid may be
  modeled as a bounded simulator-family asymmetry residual, explicitly labeled
  as simulator evidence rather than universal physics.
- Strong magnitude or direction changes imply solver epistemic uncertainty. The
  world model should represent an equivariant mean plus solver/contact
  uncertainty, not learn one directional correction.
- Exact symmetry in any alternative setting is evidence against treating the
  canonical residual as physical law.
- No model training or controller execution occurs in this round.
