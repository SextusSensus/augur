# Round 429: exact chance-gated risk dominance

## Result

**PASS.** Logical ABI v93 compares two supplied ABI v92 candidate-risk contexts only
after reconstructing their ABI v92 -> v91 -> v90 content-identity chain. It emits a
conservative pairwise relation, never an action or execution command.

## Mathematical rule

For candidates that share objective, constraint semantics, embodiment, action space,
clock domain, and confidence level, candidate \(A\) strictly dominates \(B\) exactly when

\[
E_A^+ < E_B^- \quad\land\quad \operatorname{CVaR}_A^+ < \operatorname{CVaR}_B^-.
\]

The reverse inequalities establish B dominance. Equality, interval overlap, or crossed
criteria remain indeterminate. Before this comparison, each candidate must satisfy the
exact chance constraint

\[
v_{\mathrm{possible}}/D \le n/d,
\]

using checked integer cross multiplication. Arithmetic overflow rejects the request; it
is never reinterpreted as physical inadmissibility.

## Evidence

- A-dominant and B-dominant cases reproduce under candidate swapping with the expected
  antisymmetric relation;
- overlapping, crossed, and exactly tied intervals remain indeterminate;
- equality at the exact chance threshold is admissible;
- one-sided and two-sided chance failure produce distinct abstaining statuses and take
  precedence over favorable loss intervals;
- mismatched semantics, confidence, embodiment, action space, or clock; duplicate
  candidates; stale nested identities; nonfinite values; unauthorized parents; reserved
  fields; and rational overflow all reject without changing output buffers;
- repeated calls produce byte-identical receipts;
- package 0.93 exports C17 ABI v93 and all 96 native tests pass.

Verifier: `experiments/429_risk_dominance_comparison_harness.py`. Receipt:
`data/round-429-risk-dominance-comparison.json`.

## Claim boundary

This proves a conservative comparison over supplied logical certificates. It does not
prove that the inputs are empirically calibrated, generate candidates, choose a single
action, train a policy, authorize hardware, or command a robot.
