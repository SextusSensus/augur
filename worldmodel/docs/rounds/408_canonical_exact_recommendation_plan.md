# Round 408 preregistration: canonical exact-recommendation layer

## Objective

Canonicalize ABI v52 exact-only recommendation as a typed parent of canonical ABI v71,
preserving the distinction between exact recommendation and abstention without geometric
fallback.

## Contract

Encode the ABI v52 status, recommendation evidence, chosen candidate/cost/identities, and
typed child tuple

`(kind=admissible_ranking, logical_abi=51, canonical_abi=71, id=H(E_51(ranking)))`.

For recommended status, candidate and cost must equal the first exact ABI v51 ranking.
For abstained status, candidate must be zero and no geometric candidate may be substituted.
Resolution against the canonical ABI v51 child must reconstruct the replayed ABI v52
logical certificate exactly.

## Gates

1. replay and byte-bind real recommended, geometric-only, and empty ABI v52 receipts;
2. recompute and bind canonical ABI v71 child digest;
3. enforce canonical recommended/abstained Boolean and status combinations;
4. bind recommended candidate, finite binary64 cost, objective, action space, provenance,
   and cost unit to the child;
5. forbid geometric fallback and nonzero candidate on abstention;
6. require typed child kind/logical ABI/canonical ABI/digest resolution;
7. prove decode-resolve-encode idempotence and independent-allocation equality;
8. reject malformed, noncanonical, wrong-child, NaN/infinite, and capacity failures
   atomically;
9. report parent, child graph, and combined canonical bytes;
10. deterministic C17/package API and false execution authority.

## Claim boundary

Passing will establish canonical ABI v52 over ABI v71/ABI v70. It will not complete ABI
v66 portability, make the recommendation executable, provide cryptographic authenticity,
approve hardware, deliver commands, or authorize execution.

