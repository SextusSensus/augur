# Round 405: canonical compact-certificate serialization

## Result

**PASS.** ABI v69 provides deterministic, allocation-free, pointer-free encoding and
decoding for supported ABI v68 compact tree receipts. The Round 404 fixture encodes to
exactly 280 bytes rather than exposing the 944-byte native struct layout.

## Canonical grammar

The byte stream contains:

1. ASCII magic `WMCA`;
2. little-endian schema ID `1`;
3. little-endian byte-order marker `0x01020304`;
4. exact total byte length;
5. ten active 32-bit scalar fields;
6. twelve active 64-bit scalar fields;
7. `node_count` records of four 64-bit identities plus one 32-bit depth;
8. `edge_count` 64-bit transition IDs;
9. `leaf_count` 64-bit transition IDs.

Thus the exact length is

`152 + 36 node_count + 8 edge_count + 8 leaf_count`,

with a maximum of 952 bytes under the ABI v68 capacities.

## Evidence

- decode followed by encode reproduces the exact original 280 bytes;
- the decoded native certificate is fieldwise and bytewise equal to the supported input;
- independently allocated equivalent receipts produce identical bytes;
- inactive native-array capacity and its arbitrary contents do not enter the encoding;
- changing a semantic tree field changes both canonical bytes and canonical digest;
- Boolean semantic fields admit only canonical values `0` and `1`;
- truncation, extension, bad magic, unknown schema, reversed byte-order marker, incorrect
  length, and noncanonical Boolean values fail atomically;
- insufficient output capacity leaves the output buffer and written-length sentinel
  unchanged;
- digest is 64-bit FNV-1a over canonical bytes and is explicitly non-cryptographic;
- package 0.69 advertises ABI v69; native/C17 suite passes 72/72.

Implementation: `native/worldmodel_canonical_certificate.cpp`. Verifier:
`experiments/405_canonical_certificate_harness.py`. Machine receipt:
`data/round-405-canonical-certificate.json`.

## Claim boundary

ABI v69 canonicalizes only the compact ABI v68 receipt. Its content IDs still identify
external ABI v66 replay objects using native-byte FNV-1a, so a complete replay package is
not yet platform-independent. The format provides deterministic representation and
accidental-corruption detection, not cryptographic authenticity, storage, transport,
unknown-branch discovery, path choice, hardware approval, command delivery, or execution
authority.

