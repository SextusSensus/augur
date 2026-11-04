# Round 467 preregistration: multi-sample dynamics-audit aggregation

## Objective

Aggregate a finite collection of independently validated ABI v130 held-out prediction
audits into exact per-channel and overall empirical error/coverage statistics. Preserve
dataset, partition, physical schema, horizon, and content lineage without converting a
finite audit collection into a generalization or calibration claim.

## Preregistered gates

1. validate and content-bind every ABI v130 audit before reading its measurements;
2. require one declared evaluation dataset and partition policy while rejecting reuse
   of any training transition identity as evaluation evidence;
3. reject duplicate audit identities and duplicate observation identities so repeated
   evidence cannot inflate sample counts;
4. require compatible physical channel schema, units, embodiment, action space, clock
   scale, and exact prediction horizon within each declared aggregation stratum;
5. aggregate exact integer counts for contained, partial, disjoint, discrete match, and
   discrete mismatch outcomes without silently dropping failed channels;
6. compute finite per-channel and overall mean absolute nominal error using a declared
   deterministic summation order;
7. report canonical reduced empirical containment fractions from integer counts and
   retain sample counts beside every fraction;
8. distinguish micro-aggregation across observations from macro-aggregation across
   channel strata and never substitute one for the other;
9. reject crossed lineage, mixed undeclared strata, malformed status, nonfinite errors,
   arithmetic overflow, hidden tails, reserved fields, and aliases atomically;
10. expose deterministic C17 ABI v131 while denying IID sampling, exchangeability,
    confidence bounds, future coverage, calibration, causal identification, model
    adequacy, safety, hardware approval, and execution authority.

## Claim boundary

Passing will summarize a finite, supplied evaluation collection. It will not prove that
the collection is representative, independent, exchangeable, calibrated, causally
valid, or predictive outside its declared strata. Statistical confidence and calibrated
coverage require an additional preregistered method and stronger data assumptions.
