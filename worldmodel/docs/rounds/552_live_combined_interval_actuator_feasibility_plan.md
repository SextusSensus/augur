# Round 552 live combined-interval actuator feasibility: preregistered plan

Status: preregistered  
ABI: v215

## Objective

Determine whether every generalized effort and joint velocity in the Cartesian product
of an ABI v214 combined state-and-parameter effort enclosure and its matching ABI v213
velocity enclosure satisfies the same-joint ABI v206 actuator model at one timestamp.
The evaluator covers signed transmission, efficiency, continuous and peak effort,
no-load speed, asymmetric piecewise-linear effort-speed envelopes, operating
quadrants, and temporal peak exposure.

## Finite extremum rule

For effort `tau`, velocity `v`, signed motor-per-joint ratio `r`, and efficiency `eta`,

- `omega_m = r v`,
- `tau_m = tau / (r eta)` when `tau v >= 0`,
- `tau_m = eta tau / r` when `tau v < 0`.

The zero axes partition the effort-velocity rectangle into sign cells. Inside each
open cell, motor effort is affine in `tau`, absolute motor speed is affine in `|v|`,
and quadrant identity is constant. Continuous and peak ratios are monotone in
`|tau|`; speed ratio is monotone in `|v|`. Each declared positive/negative envelope
is nonincreasing and piecewise affine in absolute speed, so the effort/envelope ratio
is maximized at maximum effort magnitude and maximum speed within each sign cell.

Therefore the Cartesian product of

- effort lower, effort upper, and zero when included; and
- velocity lower, velocity upper, and zero when included

is a complete finite candidate set, with at most nine candidates per joint. Envelope
knots may be evaluated as independent oracle points but are not additional maxima
under the registry's validated nonincreasing-envelope invariant.

Candidate arithmetic and constraint ratios will be rounded outward. The certificate
will claim complete candidate locations and conservative inclusion bounds, not exact
real-valued ratio rounding or a tight reachable effort-velocity set.

## Required gates

1. Export a fixed-capacity C17 ABI v215.
2. Consume exact content identities for ABI v214, ABI v213, ABI v211 parameter result
   and manifest, ABI v209 nominal effort, ABI v208 assembly, and ABI v206 registry.
3. Independently replay ABI v214 from its five original children and require a byte-
   identical combined effort certificate.
4. Revalidate every ABI v213 velocity interval, aggregate, unit, nominal value,
   body/joint identity, canonical trailing record, and ABI v214 lineage link.
5. Join every active joint to exactly one dimension-compatible actuator model;
   abstain on a missing model and reject duplicates, substitutions, or mismatches.
6. Evaluate the complete endpoint-plus-zero Cartesian candidate set with outward-
   rounded transmission, efficiency, speed, effort, envelope, and ratio bounds.
7. Publish effort and velocity boxes, candidate count, maximum constraint ratios,
   feasibility flags, limiting effort/velocity/motor witnesses, next exposure state,
   and stable limiting actuator/joint identity.
8. Update peak exposure exactly once when any candidate can exceed the continuous
   limit; retain the existing declared elapsed-time exposure semantics.
9. Prove the finite candidate rule against independent two-dimensional dense grids
   for positive, negative, crossing-zero, touching-zero, and degenerate rectangles;
   positive/negative transmission; motoring/regeneration; asymmetric envelopes;
   knot boundaries; all quadrants; torque and force.
10. Compare at least 500 generated rectangles against at least a 257-by-257 dense
    oracle, including boundary equality and forbidden-quadrant cases.
11. Cover serial, branched, mixed-joint lineage, missing, duplicate, non-containing,
    substituted, stale, malformed, overflow, permutation, exact tie, alias,
    deterministic, and atomic-failure cases.
12. Keep real state/parameter containment, reachable-set tightness, correlation
    preservation, statistical coverage, calibration, feedback, collision, hardware,
    safety, deployment, runtime, and execution claims false.
13. Pass complete Windows/Linux, installed-consumer, metadata, and public-header-
    parity gates.

## Correlation boundary

ABI v214 effort and ABI v213 velocity arise from related state variables, but their
published marginal intervals do not preserve the full joint reachable correlation.
ABI v215 will deliberately evaluate their Cartesian product. Passing therefore proves
feasibility for a conservative superset of the represented joint states. It may reject
an action because of an effort-velocity pair that cannot occur, but it must not claim a
pair is safe merely because correlation information was discarded.

## Claim boundary

Passing will establish conservative actuator feasibility for every pair in the
declared effort-velocity rectangles under the supplied actuator registry and exposure
state. It will not prove that the rectangles contain the real robot, that actuator
parameters are calibrated, that the rectangles are tight or physically reachable, or
that a controller may execute the action safely.
