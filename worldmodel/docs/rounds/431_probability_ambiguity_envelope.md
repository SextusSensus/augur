# Round 431: exact probability-ambiguity envelope

## Result

**PASS.** Logical ABI v95 replaces the assumption of one perfectly known scenario
distribution with a finite rational box-simplex ambiguity set around a supplied ABI v88
exact measure.

For canonical leaves \(i\), the certificate represents

\[
\mathcal P=\{p:\ell_i\le p_i\le u_i,\ \sum_i p_i=1\}.
\]

Every bound is lifted to a checked least-common denominator. The implementation proves
that the exact parent mass lies in each interval and explicitly verifies
\(\sum_i\ell_i\le1\le\sum_i u_i\). Parent containment itself supplies a constructive
nonemptiness witness; the sum test is retained as a separate defensive invariant.

## Evidence

- singleton, componentwise point, proper interval, and boundary-singleton sets reproduce;
- leaf-input permutations produce byte-identical canonical receipts;
- all exact parent masses are contained by exact integer comparison;
- missing or duplicate leaves, reversed bounds, empty-simplex declarations, stale parent
  identities, malformed parent conservation, nonzero hidden tails, and LCM/cross-product
  overflow reject without changing output buffers;
- repeated validation is byte deterministic;
- runtime, hardware, execution, ranking, action-selection, policy, and safety authority
  remain false;
- package 0.95 exports C17 ABI v95 and all 98 native tests pass.

Verifier: `experiments/431_probability_ambiguity_envelope_harness.py`. Receipt:
`data/round-431-probability-ambiguity-envelope.json`.

## Claim boundary

Passing proves algebraic consistency, not empirical coverage. The supplied intervals
still require a separately validated calibration process using physical evidence.
