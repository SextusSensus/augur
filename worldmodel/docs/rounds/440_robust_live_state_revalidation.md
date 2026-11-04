# Round 440 result: robust live-state revalidation

## Result

PASS. ABI v104 compares a complete ABI v103 freshness receipt with a caller-supplied
live observation immediately before downstream use.

Revalidation requires the conjunction

\[
M_{episode}\land M_{state}\land M_{observation}\land M_{clock}\land M_{time}
\land C_{upstream},
\]

where the state identity is exact, the observation identifier is nondecreasing, the
clock domain matches, the live sample time equals the freshness evaluation time, and
the upstream receipt is current. Every predicate is reported separately.

## Verified gates

- exact and later nondecreasing observations revalidate with complete identity lineage;
- episode, state, observation-order, clock, and sample-time mismatches each abstain and
  expose the failed predicate;
- upstream staleness necessarily abstains;
- stale identities, zero IDs, malformed nested statuses, reserved data, aliases, and
  the reserved unincrementable `UINT64_MAX` observation-sequence sentinel reject
  atomically;
- deterministic C17 ABI v104, package 1.4.0 metadata, and 107/107 native tests.

## Claim boundary

This proves consistency between caller-supplied receipts, not sensor truth or physical
invariance. Revalidation does not convert the candidate into an action, verify a
controller, activate a runtime, approve hardware, establish safety, or authorize
execution. All authority fields remain false.

Evidence: `data/round-440-robust-live-state-revalidation.json`.

