# Round 432: distributionally robust expected outcomes

## Result

**PASS.** Logical ABI v96 combines an ABI v95 rational probability ambiguity envelope
with ABI v89 dimensioned leaf-cost intervals. For each of six quantities it computes

\[
L_q=\min_{p\in\mathcal P}\sum_i p_i c_{iq}^-,\qquad
U_q=\max_{p\in\mathcal P}\sum_i p_i c_{iq}^+.
\]

The solver begins at every lower probability bound and allocates the remaining exact
common-denominator mass greedily: ascending lower cost for the minimum and descending
upper cost for the maximum. Leaf identity breaks cost ties deterministically. Floating
summation is outward rounded only after the integer allocation is complete.

## Evidence

- a point ambiguity envelope contains ABI v90's exact-distribution expected intervals;
- all six extrema contain an independent exhaustive enumeration of every feasible
  integer-mass vector;
- emitted minimizing and maximizing allocations exactly match the oracle and sum to the
  common denominator;
- upstream leaf permutations yield byte-identical receipts;
- widening the ambiguity envelope never tightens any robust interval;
- stale identities, mismatched measure chains, missing rows, changed dimensions or cost
  direction, nonfinite costs, and malformed ambiguity sums reject atomically;
- runtime, hardware, execution, ranking, action selection, CVaR, policy, and safety
  authority remain false;
- package 0.96 exports C17 ABI v96 and all 99 native tests pass.

Verifier: `experiments/432_distributionally_robust_expectation_harness.py`. Receipt:
`data/round-432-distributionally-robust-expectation.json`.

## Claim boundary

Passing proves robust expectation over supplied logical intervals. It does not prove
empirical coverage, robust CVaR, optimal control, or permission to execute an action.
