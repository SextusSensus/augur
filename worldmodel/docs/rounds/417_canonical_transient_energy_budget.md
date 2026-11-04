# Round 417: canonical transient-energy budget layer

## Result

**PASS.** After correcting logical ABI v61 witness sufficiency, canonical ABI v81
serializes shared finite-horizon electrical and thermal budgets over canonical ABI v80.

## Representation and verification

The variable `WMEB` schema-1 record has a 136-byte base, 72 bytes per active channel,
24 bytes per active bus, and 24 bytes per active thermal resource. It retains channel,
bus, and thermal membership; conversion, resistance, and supply-voltage witnesses;
derived current, electrical-energy, and copper-heat bounds; sorted resource tables;
remaining budgets; recomputed aggregates; all identities; and typed child

`(kind=11 continuous_actuator_derating, logical_abi=60, canonical_abi=80, child_digest)`.

The resolver binds the exact ABI v80 child, obtains demand and duration from that child,
and recomputes current, electrical energy, copper heat, resource aggregates, and
feasibility using the declared upward-rounding sequence. The model assumes constant
worst-case demand over the certified duration and grants no regenerative credit.

## Evidence

- nominal, permuted-membership, bus-excess, thermal-excess, and upstream-abstention
  receipts replay byte-for-byte;
- independently permuted bus and thermal input tables produce the same sorted record;
- one-bit changes to current, electrical-energy, or copper-heat witnesses are rejected;
- active two-channel/one-bus/one-thermal records are 328 bytes; abstention is 136 bytes;
- the parent plus canonical ABI v80 through v70 descendants is a 2,756-byte graph;
- package 0.81 advertises ABI v81; the strict native and C17 suite passes 84/84.

Dependency audit: `docs/rounds/417_abi61_witness_audit.md`. Implementation:
`native/worldmodel_canonical_transient_energy_budget.cpp`. Verifier:
`experiments/417_canonical_transient_energy_budget_harness.py`. Machine receipt:
`data/round-417-canonical-transient-energy-budget.json`.

## Claim boundary

Portable composition reaches logical ABI v61. Logical ABI v62 through v66 remain
native-layout dependent. This certifies supplied finite-horizon budget evidence; it does
not measure energy, model regeneration, open device I/O, deliver commands, approve
hardware, or authorize execution.

