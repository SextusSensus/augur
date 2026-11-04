# Round 425: dimensioned scenario-leaf outcomes

## Result

**PASS.** Logical ABI v89 attaches a complete six-quantity, SI-dimensioned outcome set to
every leaf of an exact ABI v88 scenario measure and derives conservative cost intervals
and upper-limit violation states.

## Quantity semantics

The fixed registry covers position error, velocity magnitude, force exposure, impulse
exposure, energy, and dimensionless terminal loss. Each kind is bound to its exact
seven-base SI exponent vector `(m, kg, s, A, K, mol, cd)`. Outcomes are nonnegative
intervals. Increasing cost preserves `[lower, upper]`; decreasing cost derives
`[-upper, -lower]`.

For upper limit \(L\), violation facts are derived as

\[
\text{possible}=u>L,\qquad \text{certain}=l>L.
\]

Equality remains admissible.

## Evidence

- three leaves carry all six quantities, for 18 complete rows;
- row and leaf permutations produce identical receipts;
- safe, possible-only, and certain violation cases are distinguished;
- decreasing monotone cost intervals are conservatively reversed;
- unit relabeling, nonfinite/reversed intervals, missing/unknown/duplicate rows, unknown
  leaves, and missing identity reject atomically;
- a different mass assignment on the same tree is rejected by full ABI v88 content
  identity binding;
- physical abstention propagates and aggregation remains unauthorized;
- package 0.89 exports ABI v89 and the native suite passes 92/92.

Verifier: `experiments/425_dimensioned_leaf_outcome_harness.py`. Receipt:
`data/round-425-dimensioned-leaf-outcomes.json`.

## Claim boundary

The outcomes are supplied and not empirically validated. This layer does not aggregate
probability-weighted cost, compute risk, rank actions, activate a runtime, approve
hardware, certify safety, or authorize execution.
