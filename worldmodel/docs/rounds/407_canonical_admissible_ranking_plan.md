# Round 407 preregistration: canonical admissible-ranking layer

## Objective

Canonicalize ABI v51 admissible ranking as the immediate parent of canonical ABI v50,
replacing its embedded candidate-partition certificate with a typed ABI v70 content
reference while preserving replayed ranking semantics.

## Contract

For replay-valid ABI v51 receipt `r` with embedded ABI v50 partition `p`, encode the ABI
v51 semantic fields and typed child identity

`(kind = candidate_partition, logical_abi = 50, canonical_abi = 70, id = H(E_50(p)))`.

Decoding plus child resolution must reconstruct a logical receipt fieldwise equivalent to
the replayed ABI v51 result. No native pointer, padding, inactive capacity, or embedded
native ABI v50 bytes may enter the parent encoding.

## Gates

1. replay and byte-bind a real ABI v51 ranking receipt;
2. recompute and bind the canonical ABI v50 child digest;
3. encode all active ranking identities, scores, ordering, counts, and status;
4. require exact typed child resolution and reject wrong kind/ABI/digest;
5. require unique canonical ordering and active-count consistency;
6. prove decode-encode idempotence and independent-allocation equality;
7. reject malformed, truncated, extended, noncanonical, duplicate, or dangling evidence
   atomically;
8. report parent, child, and combined bytes plus bounded working memory;
9. deterministic fixed-buffer C17/package API and false execution authority;
10. disclose that ABI v52 through v66 remain nonportable after this layer.

## Claim boundary

Passing will establish canonical ABI v51 over a canonical ABI v50 reference. It will not
complete ABI v66 portability, provide cryptographic authenticity, discover branches,
select executable actions, approve hardware, deliver commands, or authorize execution.

