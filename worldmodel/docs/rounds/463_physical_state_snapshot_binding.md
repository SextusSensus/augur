# Round 463: physical-state snapshot binding

## Result

PASS. ABI v127 binds a current proposal to a content-addressed, nonvisual physical-state
snapshot. The state is no longer represented only by an opaque identifier: it exposes
canonically ordered scalar channels with entity, physical quantity, component, unit,
nominal value, and uncertainty interval.

The focused snapshot contains 18 channels:

- two robot-joint channels for position and velocity;
- thirteen object channels for Cartesian position, quaternion components, linear
  velocity, and angular velocity;
- three contact channels for gap, normal force, and active state.

The vocabulary distinguishes radians, metres, radians per second, metres per second,
dimensionless orientation components, newtons, and binary state. Every nominal value
must be finite and lie inside its finite interval. Keys are strictly ordered by entity
kind, entity identifier, quantity, and component, excluding duplicates and making the
byte representation deterministic.

## Evidence

- Native C/C++ suite: 130/130 passed.
- Focused ABI v127 verifier: all ten gates passed.
- Current input preserves the minimax action and feasible intervals.
- Expired and upstream-abstained inputs preserve the snapshot but never recover action
  values.
- Crossed state/body/space/clock/tick lineage, invalid quantities or dimensions,
  duplicates, disorder, nonfinite values, inverted intervals, hidden tails, reserved
  fields, and aliases reject atomically.
- Installed package version 1.27.0 exposes ABI v127 to strict C17 consumers.

Machine-readable evidence is in
`data/round-463-physical-state-snapshot-binding.json`.

## Claim boundary

The certificate proves structural consistency and shared declared lineage. It does not
prove sensor calibration, estimator correctness, quaternion or environmental
completeness, causal relationships, safety, hardware readiness, or execution authority.
