# Round 391: typed action-intent materialization

## Result

**PASS.** ABI v55 resolves a revalidated candidate into a typed, hardware-neutral action
intent with explicit embodiment, schema, control mode, dimensions, per-axis units, and
finite values.

## Evidence

- candidate `60` materializes as two-axis joint velocity `[0.4, -0.3] rad/s`;
- catalog storage permutation produces a byte-identical intent;
- ABI v54 abstention propagates without selecting a catalog entry;
- missing/duplicate entries, wrong action space, unknown mode, excess dimensions,
  nonfinite values, incompatible units, and nonzero unused tails fail atomically;
- the ABI exposes no driver, actuator address, device mapping, or command timestamp;
- runtime-active, hardware-approved, and execution-authorized remain false;
- package 0.55 advertises ABI v55; native/C17 suite passes 58/58.

Implementation: `native/worldmodel_typed_action_intent.cpp`. Verifier:
`experiments/391_typed_action_intent_harness.py`. Machine receipt:
`data/round-391-typed-action-intent.json`.

## Meaning

The reasoning result is no longer merely an opaque candidate ID. It now has explicit
embodied semantics suitable for a robot or virtual-experience adapter to inspect, while
remaining independent of any particular actuator bus or vendor driver.

## Claim boundary

ABI v55 does not prove that the declared schema matches a physical robot, associate axes
with real joints, enforce robot-specific limits, generate a timed command, approve
hardware, or authorize execution.

