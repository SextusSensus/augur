# Round 462 preregistration: exact current-time freshness

## Objective

Join ABI v125 with a content-bound current clock observation and a caller-declared exact
maximum age. On the same clock domain, compute sample age from integer ticks and the
already-bound canonical clock scale, then classify the proposal as fresh, expired, or
upstream-abstained without using floating-point comparison.

## Preregistered gates

1. independently validate and content-bind ABI v125, the current observation, and the
   canonical maximum-age policy;
2. require the observation clock to match ABI v125 and current tick to be no earlier
   than the replay's live sample tick;
3. compute and reduce exact age with checked integer arithmetic;
4. accept equality at the maximum-age boundary, expire strictly older samples, and
   preserve upstream abstention without promotion;
5. return no action values when expired or abstained;
6. reject stale identities, crossed clocks, backward time, noncanonical thresholds,
   overflow, malformed status, hidden data, reserved fields, and aliases atomically;
7. expose deterministic C17 ABI v126 without claiming observation authenticity, clock
   accuracy/stability, IID truth, safety, controller authority, hardware approval, or
   execution.

## Claim boundary

Passing will prove freshness only relative to a caller-supplied current tick, exact
clock scale, and declared maximum age. It will not prove that the current observation
came from trusted hardware or that the clock represents physical time accurately.
