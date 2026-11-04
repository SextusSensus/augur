# Round 440 preregistration: robust live-state revalidation

## Objective

Compare a fresh ABI v103 robust proposal binding with a caller-supplied live observation
immediately before downstream use. Revalidation succeeds only when episode, exact state
identity, and clock domain match; the live observation sequence is nondecreasing; and
the sample time equals the freshness evaluation time. Every mismatch must abstain.

## Preregistered gates

1. preserve the complete ABI v103 identity and candidate lineage on success;
2. separately expose episode, state, observation-order, and time/clock match predicates;
3. abstain for any predicate mismatch or upstream abstention;
4. reject stale content, malformed status combinations, zero IDs, reserved/hidden data,
   sequence overflow, and aliases atomically;
5. prove deterministic C17 ABI v104 and installed package metadata;
6. retain no action-selection, policy, runtime, hardware, safety, or execution authority.

## Claim boundary

Passing will prove exact identity and time consistency between two caller-supplied
receipts. It will not prove sensor truth, physical invariance between samples,
controller safety, hardware readiness, or permission to execute an action.
