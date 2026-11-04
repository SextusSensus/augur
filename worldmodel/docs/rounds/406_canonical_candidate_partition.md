# Round 406: canonical candidate-partition root

## Result

**PASS for the required ABI v50 base layer; full ABI v66 portability remains open.** The
dependency audit showed that canonical branch-family packaging must be built bottom-up
across sixteen embedded-certificate levels. ABI v70 now canonicalizes the first
self-contained certificate on that path: ABI v50 candidate partition.

## Canonical grammar

The `WMCP` schema-1 record contains a little-endian framing header, accepted flag, total
candidate count, four category counts, evidence/action-space/provenance identities, then
only the active exact, geometric, rejected, and unresolved candidate IDs in that order.
Its exact length is

`64 + 8 candidate_count`,

with a maximum of 320 bytes. IDs within each category must be strictly increasing and all
IDs must be nonzero and globally unique across categories.

## Evidence

- a real ABI v50 partition produced from five ABI v49 outcomes round-trips fieldwise and
  re-encodes byte identically;
- the five-candidate fixture encodes to 104 bytes;
- independent allocation produces identical bytes;
- inactive native array capacity is excluded;
- semantic mutation changes canonical bytes and digest;
- cross-category duplicates and unsorted category IDs are rejected;
- truncation, extension, bad magic/schema/endianness/length, and insufficient capacity
  fail atomically;
- package 0.70 advertises ABI v70; native/C17 suite passes 73/73.

Implementation: `native/worldmodel_canonical_candidate_partition.cpp`. Verifier:
`experiments/406_canonical_candidate_partition_harness.py`. Machine receipt:
`data/round-406-canonical-candidate-partition.json`.

## Claim boundary

ABI v70 establishes a portable logical identity for ABI v50 only. ABI v51 through v66
remain native-layout-dependent and must not yet be advertised as a portable branch-family
package. The digest remains non-cryptographic. This layer does not discover branches,
select actions, approve hardware, deliver commands, or authorize execution.

