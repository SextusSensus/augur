# Round 441 result: robust typed action proposal

## Result

PASS. ABI v105 binds a successfully revalidated ABI v104 candidate and live-state
identity to a bounded typed action proposal with at most 32 channels.

Supported modes and compatible units are:

| Mode | Units |
|---|---|
| Joint position | radian or meter |
| Joint velocity | radian/second or meter/second |
| Joint torque | newton-meter |
| Normalized gripper | dimensionless normalized value |

Every active channel contains a strictly ordered nonzero axis identity, unit, finite
value, and finite lower/upper limits satisfying

\[
\ell_i\le u_i\le h_i.
\]

Normalized gripper bounds additionally lie within \([0,1]\), and gripper proposals
contain exactly one channel. Unused capacity must be bitwise zero.

## Verified gates

- all four modes preserve candidate, revalidation, embodiment, action-space, context,
  and live-state lineage;
- invalid units, duplicate or unordered axes, nonfinite values, reversed/out-of-bound
  commands, invalid modes, gripper dimensional errors, hidden tails, stale identities,
  and semantic mismatches reject atomically;
- upstream abstention accepts only a structurally empty action and emits no channels;
- deterministic C17 ABI v105, package 1.5.0 metadata, and 108/108 native tests.

## Claim boundary

This is a typed mathematical proposal, not an actuator command. Bounds are
caller-declared and have not yet been checked against a particular robot's calibrated
axes, rate limits, dynamics, or safety system. Controller, policy, runtime, hardware,
safety, and execution authority remain false.

Evidence: `data/round-441-robust-typed-action-proposal.json`.

