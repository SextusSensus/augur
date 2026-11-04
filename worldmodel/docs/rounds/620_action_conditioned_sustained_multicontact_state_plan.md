# Round 620 plan: action-conditioned sustained multicontact state

Status: sealed on 2026-08-17; preregistered before implementation  
Target ABI: v267

## Objective

Extend the instantaneous ABI v266 impact event into a bounded time-stepping state
for contacts that persist under robot action, gravity, support, friction, and rest.
The model must preserve explicit contact memory and solve the entire active set
together, allowing a robot or virtual experience to reason about resting support,
sliding, sticking, separation, and stacked bodies without manufacturing impulses
from arbitrary contact order.

## Preregistered construction

Represent each contact with canonical body identities, contact frames, accumulated
normal/tangential impulse, and a discrete mode: separated, impacting, sticking, or
sliding. At each declared step, combine external action wrench, gravity, mass and
inertia, contact Jacobians, and prior contact memory in one coupled constrained
update. Use a bounded complementarity/maximum-dissipation solve, propagate body pose
and twist, then reconcile the next active set without retroactively changing the
parent receipt.

## Gates

1. A zero-duration newly impacting step reduces to the applicable ABI v266 scene.
2. A body resting on a support remains non-penetrating without energy creation or
   unbounded impulse drift across repeated steps.
3. A symmetric three-body stack maintains support and is invariant to body/contact
   order; deleting one support produces the expected causal fall/separation branch.
4. Sub-threshold tangential action sticks; super-threshold action slides at the
   Coulomb boundary; reversing action preserves the declared symmetry.
5. Contact creation, persistence, stick/slip transition, and separation retain
   immutable lineage and conserve momentum whenever no external impulse applies.
6. Replay, time translation, proper rigid-frame transformation, quaternion-sign
   equivalence, step refinement, and uncertainty/contact-set monotonicity pass.
7. Solver nonconvergence, inconsistent contact memory, non-SPD inertia, invalid
   incidence, malformed values, tampering, capacity overflow, and aliases fail
   atomically or return explicit unresolved abstention as preregistered.
8. Strict build, installed C consumer, metadata/header parity, predecessor chain,
   and full regression gates pass.

## Claim boundary

This round targets bounded sustained rigid-body contact state and support mechanics.
It will not establish compliant deformation, articulated-body joint constraints,
learned material parameters, calibrated probability, arbitrary long-horizon
stability, safety certification, real-time control, hardware validation, controller
authority, or execution.
