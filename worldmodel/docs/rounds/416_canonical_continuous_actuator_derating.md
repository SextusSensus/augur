# Round 416: canonical continuous-actuator derating layer

## Result

**PASS.** After correcting ABI v60 witness sufficiency, ABI v80 canonicalizes continuous
electrothermal actuator derating over canonical ABI v79 dynamics.

## Representation and verification

The variable `WMCA` schema-1 record has a 128-byte base and 176 bytes per active actuator.
It retains eight physical interval pairs, channel/actuator identities, dynamics demand,
derived current and force capacities, and typed child

`(kind=10 dynamic_envelope_coupling, logical_abi=59, canonical_abi=79, child_digest)`.

The resolver recomputes voltage headroom, resistance-limited current, continuous-current
clipping, thermal derating, and motor/transmission/efficiency force capacity with every
specified downward-rounding operation. It then recomputes symmetric demand feasibility.

## Evidence

- nominal, permuted, thermal-derated, supply-derated and upstream-abstention receipts replay;
- one-bit current-capacity and force-capacity tampering is rejected;
- two-actuator records are 480 bytes and abstention is 128 bytes;
- the parent plus ABI v79 through v70 descendants forms a 2,428-byte graph;
- package 0.80 advertises ABI v80; native and C17 suite passes 83/83.

Dependency audit: `docs/rounds/416_abi60_witness_audit.md`. Implementation:
`native/worldmodel_canonical_continuous_actuator_derating.cpp`. Verifier:
`experiments/416_canonical_continuous_actuator_derating_harness.py`. Receipt:
`data/round-416-canonical-continuous-actuator-derating.json`.

## Claim boundary

Portable composition reaches logical ABI v60. ABI v61 through v66 remain native-layout
dependent. This certifies supplied actuator evidence; it does not characterize hardware,
open device I/O, approve hardware, deliver commands, or authorize execution.

