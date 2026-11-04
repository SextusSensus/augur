# Round 434: distributionally robust terminal-loss CVaR

## Result

**PASS after witness correction.** Logical ABI v98 computes lower and upper terminal-loss
CVaR across every distribution in an ABI v95 probability ambiguity envelope for an exact
rational confidence level.

The initial threshold-local witness rule was rejected by the focused audit: it could
produce the correct minimax value while emitting a tied distribution whose own CVaR did
not attain that value. The corrected construction first derives the stochastic extremal
distributions—free mass moves toward the lowest lower losses for the lower endpoint and
toward the highest upper losses for the upper endpoint—then minimizes the
Rockafellar-Uryasev expression over canonical loss thresholds for each fixed distribution.

## Evidence

- point ambiguity envelopes contain ABI v91 CVaR at confidence levels 1/2, 3/5, and 4/5;
- proper-envelope endpoints contain exhaustive high-precision enumeration of every
  feasible integer-mass distribution;
- both emitted distributions are feasible and genuinely attain the corresponding
  exhaustive endpoint; threshold values are canonical loss atoms;
- widening ambiguity cannot tighten the CVaR interval;
- equal-loss threshold ties and upstream leaf permutations are byte deterministic;
- invalid confidence, stale identities, mismatched chains, dimensional or direction
  errors, nonfinite/reversed loss intervals, and malformed ambiguity reject atomically;
- runtime, hardware, execution, ranking, action-selection, policy, and safety authority
  remain false;
- package 0.98 exports C17 ABI v98 and all 101 native tests pass.

Verifier: `experiments/434_distributionally_robust_cvar_harness.py`. Receipt:
`data/round-434-distributionally-robust-cvar.json`.

## Claim boundary

Passing proves robust terminal-loss CVaR over supplied logical bounds. It does not prove
empirical coverage, choose an action, certify closed-loop safety, or command a robot.
