# Round 622 plan: floating-base articulated contact dynamics

Status: sealed on 2026-08-17  
Target ABI: v269

## Objective

Complete the deferred robotics gate by predicting a floating base and its articulated
joints in one coupled generalized transition. Contacts must act simultaneously on
base and joint coordinates; neither base acceleration nor articulated reaction may be
accepted as a caller-supplied causal answer.

## Preregistered construction

Construct generalized state \(\nu=[v_B^\top,\dot q^\top]^\top\) and reconstruct the
full symmetric positive-definite \((6+n)\)-dimensional mass matrix, bias/gravity
vector, actuator selection matrix, external wrench, and contact Jacobians. Solve the
bounded unilateral contact step jointly, then integrate the base on SE(3) and joints
in their declared coordinates. Emit base/link/joint transitions, contact impulses,
support reactions, momentum, work/energy, uncertainty, and lineage.

## Gates

1. Locking all six base coordinates reduces exactly to ABI v268.
2. With zero joints and contacts, free-base translation and torque-free rotation match
   independent rigid-body analytical fixtures.
3. A floating one-link system reconstructs independently derived base-joint inertia
   cross terms and conserves total spatial momentum without external wrench.
4. A supported floating two-link mechanism solves base and joint contact response
   together; removing support changes both base and end-link futures.
5. Multiple support contacts are invariant to contact/link storage order and satisfy
   nonpenetration, unilateral impulse, and friction bounds.
6. Gravity, actuator work, external wrench, contact work, kinetic/potential energy,
   and support reaction receipts close within declared tolerance.
7. Replay, time, proper rigid-frame transformation, quaternion sign, joint-axis sign,
   step refinement, and uncertainty/contact-set monotonicity pass.
8. Invalid topology/inertia/frames, singular generalized mass, inconsistent locked
   reduction, solver nonconvergence, malformed values, tampering, overflow, and aliases
   fail atomically or return explicit unresolved abstention.
9. Strict build, installed C consumer, metadata/header parity, predecessor chain, and
   full regression gates pass.

## Claim boundary

This round targets bounded tree-structured floating-base rigid dynamics with contact.
It will not establish closed loops, deformables, learned parameters, calibrated
probability, arbitrary robot families, long-horizon stability, real-time control,
hardware validation, safety certification, controller authority, or execution.
