# Round 133 Plan: Contact-Asymmetry Localization

Date: 2026-08-09  
Status: preregistered before execution

## Question

Are Round 132's reflection violations stable properties of the simulated
contact dynamics, or artifacts of pair execution order, process lifetime, and
solver configuration?

## Frozen population

Use the Round 132 velocities, held-out frictions, geometries, action map,
reflection-closed programs, objective, timing, and simulator initialization.
Include at minimum `speed_ramp`, the largest substrate violation, plus
`idle_constant` and `retract_constant` as passive negative controls. Add the
remaining programs only as a preregistered secondary audit. No model fitting or
controller execution is allowed.

## Interventions

For every exact reflected pair, execute:

1. positive then negative in one fresh simulator process;
2. negative then positive in one fresh simulator process;
3. each branch in its own fresh simulator process;
4. repeated identical-sign branches to measure deterministic repeatability;
5. each explicitly supported deterministic solver configuration, recorded with
   its complete parameter payload and never selected by outcome.

Every branch must begin with an acknowledged velocity and zero prebranch physics
substeps. Process and branch order are experimental factors, not tuning knobs.

## Measurements

- terminal displacement, velocity, and cumulative-impulse reflection error;
- same-sign repeatability error;
- contact count, first-contact time, cumulative and peak impulse, and phase of
  the first divergent contact event;
- sensitivity of reflection error to pair order, fresh-process isolation,
  friction, geometry, program, and solver configuration;
- exact record hashes and deterministic child-process reproduction.

## Decision rule

- Stable error across order, process, and deterministic repetitions supports a
  real symmetry-breaking substrate residual.
- Error that changes with pair order or process lifetime indicates hidden state
  or reset contamination and requires a substrate repair.
- Error that changes materially with solver configuration is numerical-model
  uncertainty and must be carried as such, not learned as universal physics.
- Only stable, repeatable residual structure may become a Round 134 training
  target. Controller execution remains closed in all cases.
