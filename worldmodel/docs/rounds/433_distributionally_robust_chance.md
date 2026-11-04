# Round 433: distributionally robust chance bounds

## Result

**PASS.** Logical ABI v97 combines ABI v95 probability ambiguity with ABI v89 possible
and certain violation indicators. For all six quantities it computes exact lower and
upper violation-probability numerators over the ambiguity set, together with each
extremizing probability allocation.

The solver treats violation indicators as binary costs. Starting from all probability
lower bounds, it assigns free exact mass to indicator-zero leaves first for minimization
and indicator-one leaves first for maximization; leaf identity resolves ties.

## Evidence

- point envelopes reproduce ABI v90 possible and certain chance numerators exactly after
  denominator conversion;
- all 24 extrema match exhaustive enumeration of every feasible integer-mass vector;
- every emitted allocation is feasible, sums to the common denominator, and achieves its
  reported optimum;
- certain/possible lower and upper ordering invariants hold for all quantities;
- upstream leaf permutations produce byte-identical receipts;
- widening ambiguity cannot exclude the point-envelope probability;
- stale identities, mismatched chains, nonbinary or inconsistent indicators, missing
  rows, and malformed envelopes reject atomically;
- runtime, hardware, execution, ranking, action-selection, policy, and safety authority
  remain false;
- package 0.97 exports C17 ABI v97 and all 100 native tests pass.

Verifier: `experiments/433_distributionally_robust_chance_harness.py`. Receipt:
`data/round-433-distributionally-robust-chance.json`.

## Claim boundary

These are logical bounds over a supplied ambiguity set, not empirical safety guarantees.
Passing does not establish coverage, threshold validity, closed-loop safety, or execution
authority.
