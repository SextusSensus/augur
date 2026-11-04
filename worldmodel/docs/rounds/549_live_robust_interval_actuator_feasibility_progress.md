# Round 549 live robust interval actuator feasibility: sealed progress

Status: sealed  
ABI: v212  
Date: 2026-08-16

## Result

ABI v212 joins every active generalized torque or force interval from ABI v211 to the
same-joint velocity in ABI v209 and the same-joint actuator in an ABI v206 registry.
It evaluates signed transmission, motoring/regeneration efficiency, continuous and
peak effort, motor speed, asymmetric piecewise-linear effort-speed envelopes,
quadrants, and temporal peak exposure over the complete effort interval.

For fixed velocity and transmission, motor speed is constant and motor effort is
piecewise affine in joint effort, with zero as its only branch point. Within each
open-sign region every effort-derived magnitude is monotone. The interval endpoints
plus zero when strictly interior are therefore exact finite extrema for this declared
actuator model; this is not a sampled approximation.

## Verification

- Positive, negative, zero-crossing, zero-touching, and point intervals pass for
  positive and negative velocities and transmission ratios.
- Torque, force, motoring, regeneration, asymmetric envelopes, quadrants, peak
  accumulation, boundary equality, registry permutation, and stable exact ties pass.
- Five hundred generated cases agree with independent 10,001-point dense oracles for
  absolute motor effort and continuous, peak, envelope, and quadrant results.
- Missing models abstain. Duplicate, dimension-mismatched, stale, non-containing,
  overflowing, trailing, substituted-lineage, aliased, and malformed inputs fail.
  Failures leave caller outputs byte-for-byte unchanged.
- The evaluator revalidates ABI v211 aggregate witnesses and child counts, exact
  ABI v209 nominal content, ABI v206 registry structure, and all content identities.

## Platform and packaging evidence

- Windows: 241/241 tests pass.
- Linux Ubuntu 24.04/GCC: 242/242 tests pass warning-clean.
- Independent installed-SDK consumers report ABI v212 on Windows and Linux.
- Installed metadata reports ABI v212 on both platforms.
- All 211 installed public headers match source on both platforms.
- Public header SHA-256:
  `5CDDCFB4E360E5F9DDF15BF14E9D4CB15225624082147D99858218C6CC21822F`.

## Preserved boundary

The certificate proves declared-model actuator feasibility for every effort value in
the supplied ABI v211 boxes at the exact supplied velocities and timestamp. It does
not prove those boxes contain the real robot, that every coefficient combination is
physically realizable, or that actuator parameters are calibrated. Statistical
coverage, feedback performance, collision freedom, controller authorization,
hardware approval, safety approval, deployment, runtime activity, and execution
authority remain false.
