# Round 408: canonical exact-recommendation layer

## Result

**PASS.** ABI v72 canonicalizes ABI v52 exact-only recommendation and replaces its
embedded native ABI v51 ranking with a typed reference to canonical ABI v71 content.

## Representation

The fixed 108-byte `WMER` schema-1 record stores the recommendation state, evidence and
identity bindings, exact IEEE-754 binary64 cost bits, and child tuple

`(kind=2 admissible_ranking, logical_abi=51, canonical_abi=71, child_digest)`.

The only canonical states are exact recommendation and abstention. A recommendation must
equal the first exact-ranked child candidate and cost bit for bit. Abstention requires no
exact-ranked child, candidate zero, and canonical positive zero cost. A geometric-only
ranking therefore abstains; it is never silently promoted to an exact recommendation.

## Evidence

- real recommended, geometric-only, and empty ABI v52 receipts resolve byte for byte;
- decode-resolve-encode preserves identical canonical content;
- the canonical ABI v71 child digest and all shared identities are recomputed and bound;
- inactive native capacity does not affect canonical identity;
- wrong child, malformed framing, geometric fallback, noncanonical zero, NaN, and
  insufficient capacity fail atomically;
- the 108-byte parent plus 136-byte ABI v71 and 104-byte ABI v70 descendants form a
  348-byte recommended-case canonical graph;
- package 0.72 advertises ABI v72; the native and C17 suite passes 75/75.

Implementation: `native/worldmodel_canonical_exact_recommendation.cpp`. Verifier:
`experiments/408_canonical_exact_recommendation_harness.py`. Machine receipt:
`data/round-408-canonical-exact-recommendation.json`.

## Claim boundary

Portable canonical composition now reaches logical ABI v52. ABI v53 through v66 remain
native-layout-dependent. The digest is non-cryptographic. ABI v72 represents and checks a
proposal-only recommendation; it does not perceive the environment, execute a candidate,
approve hardware, deliver commands, or authorize execution.

