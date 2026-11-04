# Round 426: exact expected cost and chance bounds

## Result

**PASS.** Logical ABI v90 combines an exact ABI v88 leaf measure with its identity-bound
ABI v89 outcomes to derive six conservative expected-cost intervals and exact rational
possible/certain chance-violation bounds.

## Method

Leaf probabilities are lifted to the exact common denominator \(D^{d_{max}}\). In the
three-leaf fixture this is 400. Possible force violation is exactly 240/400; possible and
certain impulse violation are both exactly 120/400. Every certain numerator is no larger
than its possible numerator.

Expected-cost products, divisions, and sums are rounded outward at every operation. An
independent 100-digit Decimal calculation over the exact binary64 input values lies
inside all six reported intervals.

## Evidence

- all six dimensioned expected-cost intervals are derived;
- exact possible/certain chance numerators and ordering pass;
- high-precision references are conservatively contained;
- stale measure/outcome identities, incomplete quantities, malformed rational data,
  nonfinite cost bounds, and physically abstaining parents reject atomically;
- action ranking, CVaR, safety, runtime, hardware, and execution authority remain false;
- package 0.90 exports C17 ABI v90 and the native suite passes 93/93.

Verifier: `experiments/426_exact_expected_cost_harness.py`. Receipt:
`data/round-426-exact-expected-cost.json`.

## Claim boundary

This proves conservative aggregation of supplied probabilities and supplied outcome
intervals. Neither input is empirically validated. No scalar multi-unit objective is
formed, no action is ranked, and no deployment authority follows.
