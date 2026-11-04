# Round 413: canonical calibrated-axis transform layer

## Result

**PASS.** ABI v77 canonicalizes ABI v57 interval-affine calibration and replaces its
embedded native ABI v56 mapping with a typed reference to canonical ABI v76.

## Representation

The variable `WMCT` schema-1 record has a 120-byte base and one 40-byte tuple
`(channel, calibrated_lower, calibrated_upper, limit_lower, limit_upper)` per active axis.
It binds calibration revision/set/provenance and child tuple

`(kind=7 embodiment_axis_mapping, logical_abi=56, canonical_abi=76, child_digest)`.

Exact outward-rounded binary64 endpoints are preserved. Channels follow logical child
order, intervals and limits are finite and ordered, and containment determines the
canonical valid or abstained state. Upstream abstention is zero-dimensional.

## Evidence

- signed-scale, zero-scale, permuted, interval-escape and upstream-abstention receipts
  resolve byte for byte;
- two-axis calibration is 200 bytes and abstention is 120 bytes;
- duplicate channel, NaN, malformed framing, wrong child and capacity failures are atomic;
- the two-axis parent plus ABI v76 through v70 descendants forms a 1,212-byte graph;
- package 0.77 advertises ABI v77; the native and C17 suite passes 80/80.

Implementation: `native/worldmodel_canonical_calibrated_axis_transform.cpp`. Verifier:
`experiments/413_canonical_calibrated_axis_transform_harness.py`. Machine receipt:
`data/round-413-canonical-calibrated-axis-transform.json`.

## Claim boundary

Portable composition now reaches logical ABI v57. ABI v58 through v66 remain native-layout
dependent. This records supplied calibration evidence; it does not estimate calibration,
produce device commands, open I/O, approve hardware, or authorize execution.

