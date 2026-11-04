# Round 436 result: ambiguity-aware risk dominance

## Result

PASS. ABI v100 compares two supplied ABI v99 robust candidate-risk contexts using
exact robust chance admissibility and strict interval dominance.

For quantity index \(q\), candidate \(i\) is admissible exactly when

\[
p^{\mathrm{possible},+}_{i,q}/D \le n/d,
\]

evaluated by checked integer cross multiplication. Overflow causes atomic rejection;
it is never rounded into a decision.

When both candidates are admissible, A dominates B only if

\[
\overline E_A < \underline E_B
\quad\text{and}\quad
\overline{\mathrm{CVaR}}_A < \underline{\mathrm{CVaR}}_B.
\]

Thus equality, overlapping intervals, and crossed expectation/CVaR evidence remain
indeterminate. In minimax language, a candidate's credible worst endpoint must be
strictly better than the other candidate's credible best endpoint on both registered
risk criteria. This is deliberately stronger than comparing midpoints or nominal
estimates.

## Verified gates

- A/B dominance and swap antisymmetry;
- overlap, crossed criteria, and equality remain indeterminate;
- exact-boundary admissibility and every inadmissibility status;
- a nominally admissible but robustly inadmissible example abstains;
- semantic, embodiment, action-space, clock, confidence, and denominator mismatches;
- duplicate candidates/trees, stale identities, malformed intervals, nonfinite values,
  and rational overflow reject without modifying caller outputs;
- deterministic C17 ABI v100, package 1.0.0 metadata, and 103/103 native tests.

## Claim boundary

This establishes a conservative pairwise comparison over valid supplied contexts. It
does not prove that ambiguity bounds are empirically calibrated, generate candidates,
select or rank an action set, train a policy, certify safety, activate a runtime, or
command hardware. All such authority fields remain false.

Evidence: `data/round-436-robust-risk-dominance.json`.

