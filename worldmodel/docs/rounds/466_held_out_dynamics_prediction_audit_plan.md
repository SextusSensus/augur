# Round 466 preregistration: held-out dynamics-prediction audit

## Objective

Evaluate an ABI v129 prediction against a separately content-bound future physical-state
snapshot at the exact prediction horizon. Measure nominal error and interval containment
per channel without modifying the predictor from the evaluation observation.

## Preregistered gates

1. independently validate and content-bind ABI v129, the held-out future snapshot, and
   exact evaluation timing;
2. require identical state schema, embodiment, action space, clock domain, and horizon;
3. prove the future snapshot occurs after the predictor anchor at the declared exact
   duration;
4. compute finite signed and absolute nominal error for continuous channels;
5. classify observed uncertainty intervals as contained, partially overlapping, or
   disjoint from predicted intervals;
6. compare discrete contact state without fabricating a continuous error rate;
7. report exact integer counts and a canonical empirical containment fraction;
8. require evaluation evidence to be declared disjoint from the transition sample used
   to construct the predictor;
9. reject data reuse, crossed schema/time/clock, nonfinite arithmetic, malformed status,
   hidden tails, reserved fields, and aliases atomically;
10. expose deterministic C17 ABI v130 while denying IID assumptions, future coverage,
    calibration, causal identification, model adequacy, safety, hardware approval, and
    execution authority.

## Claim boundary

Passing will measure one held-out prediction against supplied evidence. It will not
establish generalization, calibrated uncertainty, causal correctness, or deployment
fitness.
