# Round 541 live action dimensional semantics: sealed plan

Status: sealed after preregistered implementation  
Target ABI: v204

## Objective

Bind every live canonical and target action unit code to an explicit physical
dimension before routing effort commands into actuator or multibody models. Prevent
numeric unit-code collisions from being mistaken for dimensional compatibility.

## Gap established by audit

The legacy typed-action vocabulary defines radians, metres, angular/linear velocity,
newton-metres, and normalized commands, but no named newton force unit. The legacy
actuator implementation accepts raw effort code `5` for revolute joints and raw code
`4` for prismatic joints, while code `4` denotes metres per second in the typed-action
vocabulary. ABI v198 currently requires only a nonzero unit code. Therefore numeric
equality alone cannot safely distinguish torque, linear force, and velocity across a
company adapter.

## Dimensional contract

ABI v204 introduces explicit dimension kinds:

1. angular position;
2. linear position;
3. angular velocity;
4. linear velocity;
5. torque;
6. force;
7. normalized scalar;
8. declared virtual/opaque control.

Each body action channel receives a content-addressed descriptor containing its exact
source coordinate ID, target channel ID, action kind, canonical unit code, target unit
code, and physical dimension kind. Unit codes remain identifiers; dimensional
compatibility is established only by the descriptor and action-kind rules.

Required action-kind relationships are:

- position $\rightarrow$ angular or linear position;
- velocity $\rightarrow$ angular or linear velocity;
- effort $\rightarrow$ torque or force;
- gripper $\rightarrow$ normalized scalar;
- virtual control $\rightarrow$ normalized or explicitly opaque virtual control.

For direct ABI v202 state relations, the dimension must also agree with entity,
quantity, component, and canonical state unit. Effort torque/force is never inferred
from `entity_id` or a raw integer code alone.

## Required gates

1. Export a fixed-capacity C17 ABI v204.
2. Require exact ABI v202 binding, ABI v199 materialization, ABI v198 action schema,
   ABI v186 adapter manifest, and ABI v199 interface identities.
3. Bind one unique descriptor to every target action channel, independent of
   descriptor order.
4. Require exact source-coordinate, target-channel, action-kind, and both unit-code
   matches across the lineage.
5. Enforce the action-kind/dimension table and direct-state dimensional agreement.
6. Distinguish torque and force explicitly and provide a named SI canonical force
   unit without modifying or reinterpreting prior sealed ABIs.
7. Test revolute position/velocity/torque, linear position/velocity/force, normalized
   gripper, and virtual opaque control on robot and virtual targets.
8. Reject numeric-code collision attempts, torque/force swaps, action-kind relabeling,
   duplicate/missing descriptors, opaque physical actions, trailing data, capacity,
   substitution, malformed input, and aliasing.
9. Keep unit conversion, calibration correctness, dynamics, actuator feasibility,
   collision, controller, hardware, safety, deployment, runtime, and execution
   authority false.
10. Pass complete Windows/Linux and independent installed-SDK gates.

## Claim boundary

Passing will prove an identity-bound dimensional interpretation for each action
channel. It will not prove that target unit codes use the claimed scale, that adapter
calibration is physically correct, that an actuator can produce the effort, or that
the action is dynamically feasible, safe, or authorized for execution.
