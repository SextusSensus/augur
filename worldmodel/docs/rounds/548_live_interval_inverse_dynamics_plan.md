# Round 548 live interval inverse dynamics: sealed plan

Status: sealed  
ABI: v211

## Objective

Publish a mathematically rigorous enclosure of generalized effort and transmitted body
wrench for one exact ABI v208 kinematic state when spatial inertia coefficients,
gravity/base acceleration, and external body wrenches belong to declared closed
intervals. Bind the result to the matching nominal ABI v209 evaluation.

## Why spatial-inertia intervals

Rigid-body spatial inertia depends nonlinearly on mass and centre of mass and contains
correlated matrix entries. Independent mass/COM/inertia boxes cannot be converted to
independent spatial-matrix entries and then called an exact physical parameter set.
ABI v211 therefore consumes conservative intervals over the 36 spatial-inertia
coefficients directly. An embodiment adapter or identification tool is responsible for
constructing an enclosure that contains its admissible physical parameter family.

## Interval recursion

Joint transforms, motion subspaces, positions, velocities, and accelerations from ABI
v208 remain exact except for interval base acceleration and gravity. For each body,

`V_i = X_i V_parent + S_i qdot_i`,

`A_i = X_i A_parent + S_i qddot_i + crm(V_i) S_i qdot_i`,

`F_i = I_i A_i + crf(V_i) I_i V_i - W_external_i`.

Child forces are accumulated as `F_parent += X_i^T F_i`; generalized effort is
`tau_i = S_i^T F_i`. Every elementary interval addition, subtraction, and
multiplication is rounded outward with binary64 `nextafter` toward infinity. This is
an inclusion enclosure, not generally the tight interval hull because dependency may
widen it.

## Required gates

1. Export a fixed-capacity C17 ABI v211.
2. Consume exact content identities for matching accepted ABI v208 and ABI v209
   certificates plus one uncertainty manifest.
3. Revalidate complete child certificates, lineage, dimensions, flags, identities,
   finite values, canonical trailing zeros, and no-authority boundaries.
4. Require one unique uncertainty record per body in arbitrary input order.
5. Require every lower endpoint to be no greater than its upper endpoint and require
   the nominal ABI v208 spatial inertia, gravity/base acceleration, and external wrench
   to be contained componentwise.
6. Reconstruct exact transforms, topology, motion subspaces, and velocities from ABI
   v208 and propagate interval acceleration, wrench, and effort through the complete
   fixed-base tree using directed rounding.
7. Publish per-body transmitted-wrench intervals, active-joint torque/force intervals,
   widths, stable widest/maximum-absolute witnesses, and nominal containment.
8. Independently verify single prismatic/revolute closed forms, gravity and external-
   wrench uncertainty, serial/branched accumulation, fixed joints, and zero-width
   reduction against ABI v209.
9. Compare at least 1,000 generated samples drawn inside preregistered interval boxes
   with the published enclosure, including signed off-diagonal spatial inertia terms.
10. Exercise body-record permutation, exact ties, missing/duplicate records,
    non-containing intervals, malformed/trailing evidence, lineage substitution,
    aliasing, byte determinism, infinities/NaNs, overflow refusal, and atomic failure.
11. Set interval inclusion and nominal containment true while keeping physical
    admissibility of every coefficient combination, statistical coverage, identified
    parameter truth, calibrated hardware, actuator feasibility, feedback, collision,
    controller, safety, deployment, runtime, and execution authority false.
12. Pass full Windows/Linux, installed-consumer, metadata, and public-header parity
    gates.

## Claim boundary

Passing will prove that every finite coefficient combination represented by the
declared interval arithmetic is enclosed by the published torque/force and body-wrench
intervals, subject to binary64 directed-rounding assumptions. It will not prove every
coefficient combination is a physically realizable rigid body, that the intervals
contain the real robot, that they carry a probabilistic coverage level, or that the
result is safe to execute.
