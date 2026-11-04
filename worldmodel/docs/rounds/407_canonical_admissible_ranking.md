# Round 407: canonical admissible-ranking layer

## Result

**PASS.** ABI v71 canonicalizes ABI v51 admissible ranking while replacing the embedded
native ABI v50 partition with a typed reference to canonical ABI v70 content.

## Representation

The `WMAR` schema-1 record stores active ranking semantics and the child tuple

`(kind=1 candidate_partition, logical_abi=50, canonical_abi=70, child_digest)`.

Each active ranked candidate stores a 64-bit candidate ID and the exact IEEE-754 binary64
cost bits. Nonfinite costs are rejected, and each exact/geometric subclass must be ordered
uniquely by `(cost, candidate_id)`. Exact and geometric IDs must be disjoint.

The parent length is `88 + 16(exact_count + geometric_count)`, bounded by 600 bytes.

## Evidence

- a real ABI v51 receipt with exact ranking `[60,50]` and geometric ranking `[10]`
  canonicalizes to 136 bytes;
- its canonical ABI v50 child is 104 bytes, for 240 combined bytes;
- resolving the canonical parent against that child reconstructs the original native ABI
  v51 certificate byte for byte;
- decode-resolve-encode reproduces identical canonical bytes;
- the ABI v50 child digest is independently recomputed and bound;
- inactive native ranking capacity is excluded;
- wrong child digest/kind, malformed framing, NaN cost, noncanonical ordering, and
  insufficient capacity fail atomically;
- package 0.71 advertises ABI v71; native/C17 suite passes 74/74.

Implementation: `native/worldmodel_canonical_admissible_ranking.cpp`. Verifier:
`experiments/407_canonical_admissible_ranking_harness.py`. Machine receipt:
`data/round-407-canonical-admissible-ranking.json`.

## Claim boundary

Portable canonical composition now reaches logical ABI v51. ABI v52 through v66 remain
native-layout-dependent. The digest is non-cryptographic. ABI v71 ranks supplied evidence;
it does not execute a candidate, discover branches, approve hardware, deliver commands, or
authorize execution.

