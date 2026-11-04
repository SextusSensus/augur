# Round 391 preregistration: typed action-intent materialization

## Objective

Resolve a revalidated candidate ID into a hardware-neutral, typed action intent so the
reasoning result has explicit embodied meaning without yet becoming a device command.

## Contract

Each action catalog entry binds candidate, action-space, embodiment, schema, control mode,
dimension, unit per axis, and finite numeric values. ABI v54 candidate `c` may materialize
only from the unique catalog entry with the same `c` and action-space identity. The output
is an immutable intent proposal.

Initial control modes are joint position, joint velocity, joint torque, and normalized
gripper position. Mixed-unit axes are explicit; implicit unit conversion is forbidden.

## Gates

1. replay and byte-bind ABI v54;
2. resolve exactly one catalog entry for the revalidated candidate;
3. bind embodiment, schema, control mode, dimensions, axis units, and values;
4. reject duplicates, missing entries, wrong action space, zero identities, excess
   dimensions, unknown modes/units, and nonfinite values atomically;
5. revalidation abstention yields intent abstention without catalog selection;
6. catalog storage permutation leaves the intent byte-identical;
7. provide no driver, bus address, actuator mapping, or command timestamp;
8. deterministic, fixed-allocation, C17/package surface;
9. retain false runtime, hardware, and execution authority;
10. disclose semantic-schema and embodiment claim boundaries.

## Claim boundary

Passing will produce a typed, hardware-neutral action proposal. It will not prove that
the schema matches a particular robot, map axes to actuators, enforce device limits,
generate a timed command, approve hardware, or authorize execution.
