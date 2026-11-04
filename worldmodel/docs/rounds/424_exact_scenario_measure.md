# Round 424: exact scenario measure

## Result

**PASS.** Logical ABI v88 binds exact fixed-point conditional masses to every edge of a
validated ABI v67 hybrid scenario tree and derives reduced exact rational leaf masses.

## Mathematics and representation

For common denominator \(D\), every expanded node conserves mass exactly:

\[
\sum_{e\in\operatorname{out}(i)}m_e=D.
\]

Leaf mass is derived from the path product, never supplied by the caller. The accepted
two-level fixture uses root masses \(2/5,3/5\) and child masses \(1/4,3/4\), yielding
leaf masses \(3/5,1/10,3/10\), whose sum is exactly one.

The denominator is bounded by \(D\le7131\). This is the maximum value allowing five edge
factors—the maximum for a leaf emitted below a depth-four node—to remain representable
in `uint64_t`. Every multiplication is checked independently for overflow.

## Evidence

- exact derived leaf rationals and conservation pass;
- edge input permutations produce identical logical receipts;
- valid and physically abstaining trees preserve their respective states;
- missing, duplicate, unknown, zero, oversized, nonconserving, denominator-bound, and
  internally stale topology evidence reject atomically;
- the tree is bound by its canonical ABI v87 digest;
- package 0.88 exports C17 logical ABI v88;
- the full native suite passes 91/91.

Verifier: `experiments/424_exact_scenario_measure_harness.py`. Machine evidence:
`data/round-424-exact-scenario-measure.json` and
`data/round-424-denominator-bound-audit.json`.

## Scientific boundary

This layer proves probability algebra, not probability accuracy. The masses are supplied,
not learned or empirically calibrated. The certificate cannot yet evaluate outcomes,
costs, chance constraints, expected utility, or CVaR, and grants no runtime, hardware,
safety, or execution authority.

The next dependency is a dimensioned, identity-bound leaf-outcome and cost contract.
