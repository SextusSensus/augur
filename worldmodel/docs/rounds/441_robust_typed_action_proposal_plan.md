# Round 441 preregistration: robust typed action proposal

## Objective

Bind a successfully revalidated ABI v104 candidate to a bounded, typed, unit-bearing
action proposal suitable for later embodiment-specific adapters. Support joint torque,
joint velocity, joint position, and gripper-command modes without executing any command.

Each channel must declare an axis identity, command value, lower and upper limits, and
unit kind. The proposal must bind the action payload to the exact candidate, embodiment,
action space, live-state identity, and ABI v104 content identity.

## Preregistered gates

1. preserve exact candidate/revalidation lineage for all four action modes;
2. require finite values, ordered bounds, in-bound commands, unique nonzero axes,
   mode-compatible units, and zeroed unused capacity;
3. abstain on an upstream ABI v104 abstention and emit no action channels;
4. reject stale identities, candidate/action-space/embodiment mismatches, malformed
   modes, duplicate axes, nonfinite values, hidden tails, and aliases atomically;
5. prove deterministic C17 ABI v105 and installed package metadata;
6. retain no controller, policy, runtime, hardware, safety, or execution authority.

## Claim boundary

Passing will establish a typed proposal representation and identity binding. It will
not prove actuator compatibility, calibration, rate/effort feasibility, controller
stability, hardware safety, or permission to transmit commands.
