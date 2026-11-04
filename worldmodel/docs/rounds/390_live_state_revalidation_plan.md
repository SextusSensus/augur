# Round 390 preregistration: live-state revalidation checkpoint

## Objective

Require a second, independently identified state observation to match the episode and
state revision bound into ABI v53 before a current proposal may pass a revalidation
checkpoint.

## Contract

Let the proposal bind `(episode, state_hash, observation_id)` and let the revalidation
sample bind `(episode', state_hash', observation_id')`. Revalidation may pass only when

`episode' = episode`, `state_hash' = state_hash`, and `observation_id' >= observation_id`,

while the ABI v53 envelope remains current at the revalidation tick. Any state mismatch,
episode mismatch, observation regression, or expiry must abstain. Equality of hashes is
identity equality, not a metric claim about physical closeness.

## Gates

1. replay and byte-bind ABI v53;
2. bind independent revalidation evidence and sample identity;
3. pass exact episode/state matches with nonregressing observation IDs;
4. abstain on state or episode mismatch and observation regression;
5. abstain if the proposal is no longer current at revalidation;
6. bind one clock domain and reject cross-domain comparison;
7. ensure changes to a failed sample cannot mutate the original proposal receipt;
8. deterministic, fixed-allocation, C17/package surface;
9. retain false runtime, hardware, and execution authority;
10. disclose hash-collision, sensor-integrity, and claim boundaries.

## Claim boundary

Passing will establish identity-level state continuity under supplied evidence. It will
not establish sensor truth, collision-free hashing, state-estimation accuracy, controller
stability, hardware approval, command generation, or execution authorization.
