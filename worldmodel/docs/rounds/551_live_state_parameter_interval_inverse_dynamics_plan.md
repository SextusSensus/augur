# Round 551 live state-and-parameter interval inverse dynamics: preregistered plan

Status: preregistered  
ABI: v214

## Objective

Propagate ABI v213 joint position, velocity, and acceleration intervals together with
ABI v211 spatial-inertia, gravity, base-acceleration, and external-wrench intervals
through the complete fixed-base recursive Newton-Euler algorithm.

## Interval mathematics

All elementary arithmetic is rounded outward with binary64 `nextafter`. A portability
audit found no common correctly-directed transcendental library in the supported MSVC
and GCC build environments. The preregistration therefore uses a self-contained,
rigorous alternative rather than assuming a libm error bound: on `[-4,4]` radians,
sine and cosine are enclosed by outward-rounded degree-29/30 Taylor interval sums plus
an explicit Lagrange remainder. Inputs extending outside that audited domain return
the conservative enclosure `[-1,1]` and increment a saturation witness. The result is
an inclusion bound, not the tight trigonometric range.

Rodrigues rotation entries, spatial transforms, transformed parent motion,
`S qdot`, `S qddot`, motion cross products, force cross products, inertia products,
external-wrench subtraction, and reverse child-wrench transport are then evaluated by
directed interval arithmetic. Dependency loss may widen the result, but cannot be
silently presented as a tight hull.

## Required gates

1. Export a fixed-capacity C17 ABI v214.
2. Consume exact content identities for ABI v213 state intervals, ABI v211 parameter-
   uncertainty result and manifest, ABI v209 nominal effort, and ABI v208 assembly.
3. Independently replay ABI v209 and ABI v211 and require byte-identical supplied
   nominal and parameter-only certificates.
4. Revalidate every ABI v213 joint interval, aggregate witness, lineage identity,
   nominal value, unit, body/joint match, finite bound, and canonical trailing record.
5. Construct outward-rounded interval revolute and prismatic spatial transforms for
   every body; fixed transforms remain exact declared constants enclosed outward.
6. Propagate interval motion, acceleration, inertia, bias force, external wrench, and
   reverse transmitted wrench through fixed, serial, and branched trees.
7. Publish torque/force and transmitted-wrench enclosures, stable widest and maximum-
   absolute witnesses, trigonometric saturation count, and explicit inclusion flags.
8. Prove sine/cosine bounds against dense phase grids across ordinary, critical-point,
   wraparound, degenerate, negative, domain-boundary, and saturated large-magnitude
   intervals; independently verify Taylor remainder construction.
9. Test at least 2,000 physically realizable sampled multibody states and parameters
   against the independent nominal ABI v9 kernel, including Coriolis/centrifugal,
   gravity, external wrench, revolute/prismatic, serial, branched, and mixed cases.
10. Cover zero-width equivalence, permutations, exact ties, overflow, missing,
    duplicate, non-containing, substituted, stale, malformed, aliased, deterministic,
    and atomic-failure cases.
11. State only an inclusion enclosure. Keep tight-hull, real-state/parameter
    containment, statistical coverage, calibration, actuator feasibility, feedback,
    collision, hardware, safety, deployment, runtime, and execution claims false.
12. Pass complete Windows/Linux, installed-consumer, metadata, and header-parity gates.

## Claim boundary

Passing will prove that every finite computation represented by the declared binary64
state and parameter boxes is enclosed by the published interval recursive Newton-Euler
result under the specified directed-rounding implementation. It will not prove the
boxes contain the real robot or environment, that all independent combinations are
physically realizable, or that the enclosure is tight enough for safe control.
