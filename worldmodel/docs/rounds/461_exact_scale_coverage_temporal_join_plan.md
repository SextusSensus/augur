# Round 461 preregistration: exact-scale coverage-temporal join

## Objective

Join ABI v124 with the ABI v111 exact rational clock-scale receipt for the same ABI v110
replay. Verify the shared replay identity, clock, candidate, robust context, embodiment,
action space, live-state identity, and elapsed ticks. Replace the floating duration in
the joined output with its exact reduced rational lineage.

## Preregistered gates

1. content-bind and independently validate ABI v124 and ABI v111;
2. accept only the valid ABI v124 plus feasible ABI v111 conjunction;
3. propagate either abstention as a typed empty result;
4. require exact replay/candidate/context/body/space/live-state/clock/tick correspondence;
5. preserve statistical evidence and exact elapsed-seconds numerator/denominator;
6. reject stale or crossed identities, noncanonical rational duration, overflow-corrupted
   arithmetic, malformed status, hidden data, reserved fields, and aliases atomically;
7. expose deterministic C17 ABI v125 without claiming present freshness, oscillator
   truth, IID truth, safety, controller/policy authority, hardware approval, or execution.

## Claim boundary

Passing will establish an exact rational duration for the same recorded replay already
qualified by conditional coverage evidence. It will not prove the clock's physical
accuracy or stability, determine whether the sample is fresh at the current time, or
authorize any physical action.

