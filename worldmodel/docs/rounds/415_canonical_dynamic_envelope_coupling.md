# Round 415: canonical dynamic-envelope coupling layer

## Result

**PASS.** After correcting ABI v59 witness sufficiency, ABI v79 canonicalizes conservative
interval dynamics and replaces its native ABI v58 temporal receipt with canonical ABI v78.

## Representation

The variable `WMDC` schema-1 record has a 128-byte base, 104 bytes per active channel, and
16 bytes per active mass-matrix entry. It retains the complete symmetric interval mass
matrix, bias, gravity, contact, disturbance, derived force and force-limit intervals. Its
typed child is

`(kind=9 temporal_channel_envelope, logical_abi=58, canonical_abi=78, child_digest)`.

Resolution independently verifies finite ordered terms, channel bijection, exact matrix
symmetry, strict interval diagonal dominance, outward-rounded force propagation against
the child's acceleration bounds, and force-limit feasibility.

## Evidence

- coupled, row-permuted, force-escape and upstream-abstention receipts resolve byte for byte;
- one-bit derived-force tampering and matrix-asymmetry tampering are rejected;
- two-channel records are 400 bytes and abstention is 128 bytes;
- the parent plus ABI v78 through v70 descendants forms a 1,948-byte graph;
- package 0.79 advertises ABI v79; the native and C17 suite passes 82/82.

Dependency audit: `docs/rounds/415_abi59_witness_audit.md`. Implementation:
`native/worldmodel_canonical_dynamic_envelope_coupling.cpp`. Verifier:
`experiments/415_canonical_dynamic_envelope_coupling_harness.py`. Machine receipt:
`data/round-415-canonical-dynamic-envelope-coupling.json`.

## Claim boundary

Portable composition reaches logical ABI v59. ABI v60 through v66 remain native-layout
dependent. This certifies supplied conservative interval dynamics; it does not identify a
model, control a robot, approve hardware, deliver commands, or authorize execution.

