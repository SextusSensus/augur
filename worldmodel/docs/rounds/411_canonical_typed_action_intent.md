# Round 411: canonical typed action-intent layer

## Result

**PASS.** ABI v75 canonicalizes ABI v55 typed physical action intent while replacing its
native ABI v54 state receipt with a typed reference to canonical ABI v74.

## Representation

The variable `WMTI` schema-1 record has a 120-byte base and one 12-byte `(unit,value_bits)`
entry per active axis. It stores status, control mode, active dimension, intent/catalog and
physical schema identities, and child tuple

`(kind=5 live_state_revalidation, logical_abi=54, canonical_abi=74, child_digest)`.

Materialization requires a revalidated child with matching candidate and action space.
Mode-specific units, finite binary64 values, dimension, and normalized-gripper arity are
validated. Abstention has dimension zero and no physical action payload.

## Evidence

- joint position, velocity, torque, gripper, and upstream-abstention receipts resolve byte
  for byte;
- two-axis records are 144 bytes, one-axis gripper is 132, and abstention is 120;
- inactive native capacity is required canonical zero and omitted from wire identity;
- malformed framing, NaN, wrong child, and insufficient capacity fail atomically;
- a two-axis parent plus ABI v74 through v70 descendants forms an 820-byte graph;
- package 0.75 advertises ABI v75; the native and C17 suite passes 78/78.

Implementation: `native/worldmodel_canonical_typed_action_intent.cpp`. Verifier:
`experiments/411_canonical_typed_action_intent_harness.py`. Machine receipt:
`data/round-411-canonical-typed-action-intent.json`.

## Claim boundary

Portable canonical composition now reaches logical ABI v55. ABI v56 through v66 remain
native-layout-dependent. Typed intent is proposal data: it does not map hardware axes,
apply calibration, approve devices, transmit values, or authorize execution.

