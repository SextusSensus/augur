# Round 448 preregistration: previous-command provenance

## Objective

Close the remaining caller-originated previous-command boundary. Join the timestamped
previous-command state used by ABI v110 to a prior proposal receipt that contains the
same candidate, target embodiment, action space, axes, units, and proposed values.
Distinguish clearly between a **proposed command** and evidence that hardware executed
or achieved it.

## Preregistered gates

1. content-bind the previous-command state and its prior proposal receipt;
2. require exact candidate, embodiment, action-space, axis, unit, value, and clock
   lineage, with explicitly defined timestamp ordering;
3. preserve ABI v111 exact clock-scale and current temporal feasibility lineage;
4. abstain when the prior proposal or current temporal chain abstains;
5. atomically reject stale identities, mixed candidates or bodies, reordered axes,
   altered values, invalid time order, malformed receipts, hidden tails, and aliases;
6. expose deterministic C17 ABI v112 while keeping execution/achievement, controller,
   runtime, hardware, policy, and safety authority false.

## Claim boundary

Passing will prove that the declared previous command equals an earlier proposal in the
model's receipt chain. It will not prove transmission, actuator acceptance, tracking,
physical achievement, safety, or execution permission. Those require hardware telemetry
and a separate observation/actuation evidence boundary.
