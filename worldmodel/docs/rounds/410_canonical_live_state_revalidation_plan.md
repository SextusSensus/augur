# Round 410 preregistration: canonical live-state revalidation layer

## Objective

Canonicalize ABI v54 live-state identity continuity as a typed parent of canonical ABI
v73, preserving revalidated-versus-abstained semantics for real-time robot state evidence.

## Contract

Encode revalidation status; episode, state, observation and clock evidence; sample time;
the four derived match predicates; selected identities; and typed child tuple

`(kind=fresh_recommendation, logical_abi=53, canonical_abi=73, id=H(E_53(fresh)))`.

Revalidation requires a current child, equal episode and state, nondecreasing observation
ID, equal sample/evaluation time, and the same clock domain. Any permitted identity or
time mismatch must abstain with candidate zero; a cross-clock comparison is invalid and
must fail atomically.

## Gates

1. replay and byte-bind exact-state, newer-observation, each mismatch, and stale-child
   ABI v54 receipts;
2. recompute and bind the canonical ABI v73 child digest;
3. recompute all four match predicates from parent and child evidence;
4. enforce canonical revalidated/abstained status and candidate combinations;
5. reject cross-clock comparison and wrong-child evidence atomically;
6. bind evidence, sample, episode, state, observation, clock, temporal, objective, action
   space, and provenance identities;
7. prove decode-resolve-encode idempotence and independent-allocation equality;
8. reject malformed, noncanonical, and capacity failures atomically;
9. report parent, descendant graph, and combined canonical bytes;
10. deterministic C17/package API and false runtime/hardware/execution authority.

## Claim boundary

Passing will establish canonical ABI v54 over ABI v73 through v70. It will verify supplied
state identity evidence, not perform perception, state estimation, sensor synchronization,
hardware approval, command delivery, or execution authorization.
