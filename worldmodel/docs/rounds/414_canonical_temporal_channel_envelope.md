# Round 414: canonical temporal channel-envelope layer

## Result

**PASS.** After correcting ABI v58 witness sufficiency, ABI v78 canonicalizes the temporal
interval envelope and replaces its native ABI v57 calibration with canonical ABI v77.

## Representation

The variable `WMTE` schema-1 record has a 128-byte base and one 104-byte channel tuple
containing initial position, initial and terminal rate, target, derived rate/acceleration,
and physical limit intervals. Its typed child is

`(kind=8 calibrated_axis_transform, logical_abi=57, canonical_abi=77, child_digest)`.

The decoder recomputes displacement-rate and acceleration bounds, including exact
one-ULP outward rounding, from retained witnesses. It then recomputes terminal-rate,
rate-limit and acceleration-limit feasibility. Channel input order cannot affect identity.

## Evidence

- static, moving-rate, permuted, rate violation, acceleration violation, boundary and
  upstream-abstention receipts resolve byte for byte;
- a one-bit mutation of a derived bound is rejected against its witnesses;
- two-channel records are 336 bytes and abstention is 128 bytes;
- malformed, duplicate, NaN, wrong-child and capacity failures are atomic;
- the two-channel parent plus ABI v77 through v70 descendants is 1,548 bytes;
- package 0.78 advertises ABI v78; the native and C17 suite passes 81/81.

Dependency audit: `docs/rounds/414_abi58_witness_audit.md`. Implementation:
`native/worldmodel_canonical_temporal_channel_envelope.cpp`. Verifier:
`experiments/414_canonical_temporal_channel_envelope_harness.py`. Machine receipt:
`data/round-414-canonical-temporal-channel-envelope.json`.

## Claim boundary

Portable composition reaches logical ABI v58. ABI v59 through v66 remain native-layout
dependent. This is a single-piece linear interval certificate, not a controller, driver,
hardware approval, command-delivery mechanism, or execution authorization.

