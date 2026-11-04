# Round 549 live robust interval actuator feasibility: preregistered plan

Status: preregistered  
ABI: v212

## Objective

Determine whether every generalized torque or force in each ABI v211 inclusion
interval fits its same-joint declared actuator model at the exact ABI v209 joint
velocity, including signed transmission, efficiency, effort-speed envelope, operating
quadrant, and temporal peak exposure.

## Exact extremum rule

For effort interval `[tau_l, tau_u]`, fixed joint velocity `v`, signed ratio `r`, and
efficiency `eta`, motor speed `omega_m = r v` is fixed. Motor effort is piecewise affine:

- `tau_m = tau / (r eta)` when `tau v >= 0`,
- `tau_m = eta tau / r` when `tau v < 0`.

Within each sign region, absolute motor effort and every effort-derived constraint ratio
are monotone in `|tau|`. Envelope magnitude is constant within each motor-effort sign
because speed is fixed. Quadrant identity is also constant within each open sign region.
Consequently, evaluating `tau_l`, `tau_u`, and zero when contained is sufficient for
the complete interval. Zero is a semantic breakpoint, not a numerical sampling point.

## Required gates

1. Export a fixed-capacity C17 ABI v212.
2. Consume exact content identities for matching accepted ABI v211 and ABI v209
   certificates plus one valid ABI v206 actuator registry.
3. Revalidate all child structure, lineage, dimensions, flags, canonical trailing
   zeros, finite intervals, nominal containment, and no-authority boundaries.
4. Join every active interval result to exactly one same-joint nominal velocity and one
   same-joint dimension-compatible actuator; abstain on missing actuator models and
   reject duplicates or mismatches.
5. Evaluate interval endpoints plus included zero for continuous effort, peak effort,
   speed, signed piecewise-linear envelope, quadrant, and peak-duration exposure.
6. Publish exact candidate count, worst effort and motor-space witnesses, every maximum
   ratio, constraint flags, next exposure state, and stable limiting actuator/joint.
7. Prove the finite extremum rule against dense independent grids for intervals wholly
   positive, wholly negative, crossing zero, touching zero, and degenerate points,
   across positive/negative velocity and transmission ratios.
8. Cover torque, force, motoring, regeneration, boundary equality, envelope-sign
   asymmetry, forbidden quadrants, peak accumulation, missing/duplicate/stale evidence,
   permutations, exact ties, lineage substitution, overflow, aliasing, determinism, and
   atomic failure.
9. Compare at least 500 generated cases to a 10,001-point independent dense oracle.
10. Mark declared robust actuator feasibility only for the complete ABI v211 effort
    boxes. Keep real parameter containment, physical coefficient realizability,
    statistical coverage, calibration, feedback, collision, controller, hardware,
    safety, deployment, runtime, and execution authority false.
11. Pass full Windows/Linux, installed-consumer, metadata, and header-parity gates.

## Claim boundary

Passing will prove that every effort value represented by each ABI v211 interval
satisfies the supplied declared actuator constraints at the exact ABI v209 velocity and
timestamp. It inherits ABI v211's coefficient-enclosure boundary and does not prove the
uncertainty box contains reality, that the actuator data are calibrated, or that a
controller can safely execute the motion.
