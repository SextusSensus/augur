# Round 545 live inverse-dynamics input assembly: sealed plan

Status: sealed  
ABI: v208

## Objective

Join ABI v207's explicit acceleration witnesses to a declared fixed-base rigid-tree
model and the complete current joint state, producing a deterministic ABI v9 inverse-
dynamics input without yet publishing or authorizing generalized effort.

## Gap selected

An acceleration witness is not an inverse-dynamics input by itself. Recursive Newton-
Euler evaluation requires a complete rooted tree, inertial parameters, gravity and
base acceleration, every active joint's position, velocity, and acceleration, and any
external body wrenches. Coordinate direction, scale, offset, physical units, body
identity, and joint identity must be explicit. Substituting zero for an unobserved
quantity would silently change the physical problem and is forbidden.

For canonical joint state `(p_c,v_c)` and declared dynamics coordinate transform

`q = s_d k_d p_c + o_d`, `qdot = s_d k_d v_c`,

let ABI v202's target transform be `x_t = s_t k_t x_c`, and evaluate ABI v207's
initial-state law as `a_t = Kp x_t + Kv v_t + b`. The assembled acceleration is

`qddot = (s_d k_d / (s_t k_t)) a_t`.

Offsets affect position but not velocity or acceleration. Revolute joints require
radian/radian-per-second state and ABI v9 angle coordinates; prismatic joints require
metre/metre-per-second state and ABI v9 position coordinates.

## Required gates

1. Export a fixed-capacity C17 ABI v208 model/binding manifest and input certificate.
2. Consume exact ABI v207 witness, ABI v202 semantic-binding, ABI v196 current-ingress,
   and content-addressed model-manifest identities.
3. Require one unique body, joint, robot-joint entity, action target, and affine
   witness for every active rigid-tree joint; fixed joints require none.
4. Require complete current position and velocity evidence for every active joint;
   missing, duplicate, stale, conflicting, or dimensionally wrong state fails closed.
5. Apply signed finite nonzero action and dynamics transforms with position offset and
   derivative-correct velocity/acceleration scaling.
6. Preserve the exact ABI v9 config, tree, external wrenches, and deterministic
   topological body order in the output certificate.
7. Require the assembled arrays to be accepted by ABI v9 without publishing its
   computed efforts; no zero-state substitution is permitted.
8. Exercise revolute, prismatic, fixed, serial and branched trees, gravity, external
   wrench, negative/nonunit transforms, nonzero offsets, robot and virtual targets,
   body/action/state permutations, exact interval boundaries, malformed topology,
   missing/duplicate mappings, lineage substitution, trailing data, aliasing, and byte
   determinism.
9. Cross-check assembled `q`, `qdot`, and `qddot` against direct equations over
   deterministic generated transforms and states.
10. Keep effort-published, actuator-feasible, continuous-feedback, calibration,
    collision, controller, hardware, safety, deployment, runtime, and execution
    authority false.
11. Pass complete Windows/Linux and independent installed-SDK gates.

## Claim boundary

Passing will prove that a complete, declared, fixed-base rigid-tree inverse-dynamics
problem has been assembled from current structured state and explicit acceleration
witnesses with exact lineage and coordinate semantics. It will not prove that the
declared inertial or calibration parameters match hardware, publish required effort,
establish actuator feasibility, model floating-base/contact dynamics, close a feedback
loop, avoid collision, or authorize execution.
