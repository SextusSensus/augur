# Round 401 preregistration: finite hybrid-sequence composition

## Objective

Compose a bounded, ordered sequence of ABI v64 mode transitions into one finite-horizon
hybrid execution proposal while preserving exact state-set continuity at every boundary.

## Contract

For transition receipts `H_0,...,H_(n-1)`, require

`target_mode(H_k) = source_mode(H_(k+1))`

and byte/identity equality between the target local certificate of `H_k` and the source
local certificate of `H_(k+1)`. Event times must be strictly increasing in one clock
domain, transition IDs unique, state/candidate/action-space/embodiment identities equal,
and the sequence length explicitly bounded.

## Gates

1. replay and byte-bind every ABI v64 receipt;
2. bind sequence ID/revision, ordered transition IDs, common clock, state, embodiment,
   candidate, and provenance;
3. require exact adjacent mode and local-certificate continuity;
4. require strictly increasing event times and unique event/transition identities;
5. bound sequence length and total horizon without integer overflow;
6. reject cycles when the declared policy is acyclic; represent allowed cycles explicitly;
7. abstain if any component transition abstains;
8. reject malformed, missing, duplicate, reordered, stale, or identity-mismatched sequence
   evidence atomically;
9. deterministic, fixed-allocation, C17/package surface and false execution authority;
10. disclose bounded-sequence, chattering, Zeno, mode-completeness, and hardware limits.

## Claim boundary

Passing will establish syntactic and certificate continuity for a bounded supplied hybrid
sequence. It will not prove mode completeness, exclude undeclared transitions, solve Zeno
behavior generally, validate event detection, approve hardware, deliver commands, or
authorize execution.
