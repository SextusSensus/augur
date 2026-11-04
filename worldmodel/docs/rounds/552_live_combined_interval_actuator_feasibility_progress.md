# Round 552 live combined-interval actuator feasibility: sealed progress

Status: sealed  
ABI: v215  
Date: 2026-08-16

## Result

ABI v215 evaluates every effort–velocity pair in the Cartesian product of an ABI v214
combined dynamics effort enclosure and its matching ABI v213 velocity enclosure
against the same-joint ABI v206 actuator model. It covers signed transmission,
motoring/regeneration efficiency, continuous and peak effort, no-load speed,
asymmetric piecewise-linear effort-speed envelopes, quadrant permissions, and peak
exposure duration.

The evaluator independently reconstructs ABI v214 from ABI v213, ABI v211, ABI v208,
and ABI v209 children and requires a byte-identical certificate. It separately invokes
the ABI v210 nominal actuator path to revalidate the actuator registry and exact
nominal lineage.

## Mathematical verification

- Effort lower/upper/included-zero crossed with velocity lower/upper/included-zero
  produces at most nine candidates and covers every effort–velocity sign cell.
- Motor effort magnitude is monotone in effort magnitude inside a sign cell; motor
  speed is monotone in velocity magnitude. Validated actuator envelopes are
  nonincreasing in absolute speed, so their worst ratio occurs at cell endpoints.
- Transmission, efficiency, speed, envelope interpolation, ratios, and elapsed peak
  exposure use outward binary64 interval arithmetic.
- Five hundred generated physical upstream cases vary acceleration, gravity, external
  load, state widths, load widths, gravity widths, transmission sign/magnitude, and
  quadrant masks. Positive-only, negative-only, and zero-crossing effort rectangles
  are all required to occur.
- Every generated rectangle is checked against an independent 257-by-257 dense grid:
  33,024,500 effort–velocity oracle points in total. All published maximum effort,
  speed, continuous, peak, and envelope ratios enclose the dense results, and quadrant
  feasibility agrees exactly.
- Torque, force, motoring, regeneration, zero axes, positive and negative
  transmission, asymmetric envelopes, forbidden quadrants, serial, branched, mixed-
  joint, and registry-permutation cases pass.
- Missing actuator models abstain. Duplicate registries, stale exposure, stale content
  identity, and aliases fail; invalid calls preserve both outputs byte-for-byte.

## Platform and packaging evidence

- Windows MSVC: 248/248 tests pass warning-clean.
- Linux Ubuntu 24.04/GCC 13.3: 249/249 tests pass warning-clean.
- Independent installed-SDK consumers report ABI v215 on Windows and Linux.
- Installed metadata reports ABI v215 on both platforms.
- All 214 installed public headers match source on both platforms.
- Public header SHA-256:
  `39CDD7CD6049BA0CBC432BD07CF2B2232C22500A44B5BC2EE5DB3DB94A3BA669`.

## Preserved boundary

The certificate is conservative over the Cartesian product of marginal effort and
velocity intervals. It does not preserve their reachable correlation and can reject a
motion because of a pair that cannot occur. It does not prove that the intervals
contain the real robot, that the actuator registry is calibrated, or that closed-loop
control, collision freedom, hardware safety, deployment, runtime activity, or
execution authority is established. All such claims remain false.
