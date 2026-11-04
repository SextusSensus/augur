# Round 550 live inverse-dynamics state interval assembly: sealed progress

Status: sealed  
ABI: v213  
Date: 2026-08-16

## Result

ABI v213 preserves the position, velocity, and ABI v207 affine-acceleration interval
images that ABI v208 previously reduced to one nominal dynamics state. Each active
revolute or prismatic joint is joined through the exact body, joint, entity, component,
target-channel, snapshot, semantic-binding, witness, and model identities.

The evaluator independently reruns ABI v208 from its original children and requires a
byte-identical nominal assembly. It then applies the declared signed action and
dynamics transforms, including position offsets, with endpoint reordering. Every ABI
v208 nominal position, velocity, and acceleration must lie inside the corresponding
published dynamics-coordinate interval.

## Mathematical verification

- Revolute, prismatic, mixed, fixed-child, position-target, velocity-target, negative
  transform, nonzero offset, zero-width, and boundary cases pass.
- One thousand generated position/velocity boxes, affine laws, signs, and scales agree
  with independent exhaustive four-corner oracles for all three dynamics quantities.
- Arbitrary signs correctly reverse endpoints without reversing interval order.
- Missing, duplicate, wrong-unit, nonfinite, trailing, malformed affine-image,
  substituted-lineage, aliased, and stale-child inputs fail atomically.
- Exact ties use stable smallest-joint witnesses; canonical unused storage is checked
  transitively by the independently replayed ABI v208 evaluator.

## Platform and packaging evidence

- Windows: 243/243 tests pass.
- Linux Ubuntu 24.04/GCC 13.3: 244/244 tests pass warning-clean.
- Independent installed-SDK consumers report ABI v213 on Windows and Linux.
- Installed metadata reports ABI v213 on both platforms.
- All 212 installed public headers match source on both platforms.
- Public header SHA-256:
  `CD1D999E4BFC9A9C6A8920311C543A3B0E53E882CC6C33D8954DFBE68B202C3E`.

## Preserved boundary

The certificate establishes the declared binary64 affine endpoint images and nominal
containment. It does not yet propagate these intervals through configuration-dependent
trigonometric transforms or recursive Newton-Euler dynamics, and therefore does not
publish an uncertain-state effort enclosure. Real-state containment, sensor or model
truth, calibration, actuator feasibility, feedback, collision freedom, hardware or
safety approval, deployment, runtime activity, and execution authority remain false.
