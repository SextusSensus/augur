# Round 445 preregistration: verified clock-lineage join

## Objective

Close Round 444's explicit clock-lineage gap by joining an ABI v108 slew receipt with
the ABI v104 live-state revalidation from which its candidate lineage originated.
Require exact content identities and equality of candidate, context, embodiment,
action-space, live-state, and current clock domain.

The resulting receipt carries a verified clock identity for later temporal/dynamics
stages. An ABI v108 abstention remains an abstention; the join grants no new authority.

## Preregistered gates

1. accept a fully matching feasible chain and preserve both complete content identities;
2. abstain when ABI v108 abstains or ABI v104 is not revalidated;
3. reject candidate, context, embodiment, action-space, live-state, clock, or sample-time
   lineage mismatches atomically;
4. reject stale hashes, malformed nested statuses, zero IDs, hidden/reserved data, and
   aliases atomically;
5. prove deterministic C17 ABI v109 and installed package metadata;
6. retain no limiter, controller, policy, runtime, hardware, safety, or execution authority.

## Claim boundary

Passing will establish internal clock and identity lineage across two supplied receipts.
It will not prove physical clock synchronization, sensor truth, temporal actuator
feasibility beyond ABI v108, controller safety, or execution permission.
