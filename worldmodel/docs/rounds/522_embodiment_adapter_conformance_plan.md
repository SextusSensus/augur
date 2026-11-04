# Round 522 preregistration: embodiment-adapter conformance

## Objective

Bind an ABI v185 registered model candidate to one immutable embodiment adapter and
verify finite syntactic/numerical conformance between a company-specific robot or
virtual-agent interface and the canonical world-state/action schemas.

## Product necessity

This is the practical plug-in boundary. A company should supply an embodiment
descriptor and adapter package rather than modify the reasoning mathematics. Before
any runtime loading, the SDK must verify units, frames, dimensions, channel meanings,
action modes, timing declarations, and artifact identities.

## Planned adapter contract

The presealed adapter manifest will bind:

- exact ABI v185 registration and adapter-package identities;
- embodiment descriptor and kinematic-model identities;
- source sensor/state schema and canonical world-state schema;
- canonical action schema and target actuator-command schema;
- SI unit scales, coordinate-frame handedness, axis order, and sign conventions;
- joint, object, contact, uncertainty, and memory channel dimensions;
- supported position, velocity, torque, and gripper action modes;
- declared update rate, latency budget, missing-data policy, and saturation policy;
- robot, hardware-in-loop, simulator, or virtual-experience target class.

## Preregistered gates

1. bind ABI v185 certificate/summary and every adapter artifact by exact identity;
2. require a registered candidate and matching canonical state/action schemas;
3. verify canonical finite test vectors through state and action mappings;
4. reject unit-scale, handedness, axis-order, sign, dimension, and action-mode errors;
5. reject NaN/non-finite values, undeclared saturation, and missing-channel invention;
6. keep robot and virtual adapters under the same canonical contract while preserving
   their target-class distinction;
7. complete blocked-candidate conformance as false rather than abstaining;
8. distinguish unavailable adapter artifacts from capacity abstention;
9. reject mutable, mixed-run, resealed, reserved, aliased, and partial inputs; and
10. deny semantic physical correctness, real-time guarantees, safety, controller,
    runtime loading, hardware approval, and execution authority.

## Controls

The positive controls will include one robot adapter and one virtual adapter sharing
canonical schemas. Negatives will independently alter meter scale, frame handedness,
joint order, torque sign, gripper mode, dimensions, and latency declaration while
retaining readable metadata. A blocked ABI v185 candidate must not become conformant.

## Claim boundary

Passing will prove only finite adapter conformance to declared schemas and test vectors.
It will not prove that perception is correct, actions are safe, dynamics generalize,
deadlines are met, or commands may be sent to hardware.

