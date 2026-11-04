# Round 412: canonical embodiment-axis mapping layer

## Result

**PASS.** ABI v76 canonicalizes ABI v56 embodiment-axis mapping and replaces its embedded
native ABI v55 intent with a typed reference to canonical ABI v75.

## Representation

The variable `WMEM` schema-1 record has a 120-byte base and one 36-byte logical-axis tuple
`(channel, unit, value_bits, lower_bits, upper_bits)`. It binds revision, manifest,
embodiment and schema identities and child tuple

`(kind=6 typed_action_intent, logical_abi=55, canonical_abi=75, child_digest)`.

Axis tuples are emitted in logical order regardless of input manifest order. Channels are
unique, limits are finite closed intervals, and valid-versus-abstained status is recomputed
from exact value and limit bits. Upstream abstention is zero-dimensional.

## Evidence

- interior, closed-boundary, out-of-limit, permuted-manifest and upstream-abstention
  receipts resolve byte for byte;
- two-axis mappings are 192 bytes and abstention is 120 bytes;
- duplicate channel, NaN, malformed framing, wrong child and capacity failures are atomic;
- the two-axis parent plus ABI v75 through v70 descendants forms a 1,012-byte graph;
- package 0.76 advertises ABI v76; the native and C17 suite passes 79/79.

Implementation: `native/worldmodel_canonical_embodiment_axis_mapping.cpp`. Verifier:
`experiments/412_canonical_embodiment_axis_mapping_harness.py`. Machine receipt:
`data/round-412-canonical-embodiment-axis-mapping.json`.

## Claim boundary

Portable composition now reaches logical ABI v56. ABI v57 through v66 remain native-layout
dependent. This validates supplied mapping evidence; it does not discover or calibrate
hardware, open I/O, deliver commands, approve hardware, or authorize execution.

