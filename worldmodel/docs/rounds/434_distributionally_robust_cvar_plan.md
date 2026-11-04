# Round 434 preregistration: distributionally robust terminal-loss CVaR

## Objective

Compute lower and upper terminal-loss CVaR over every distribution in an ABI v95
ambiguity set, using ABI v89 terminal-loss intervals and an exact rational confidence
level \(\alpha=a/b\).

For a loss vector \(L\), use the Rockafellar-Uryasev representation

\[
\operatorname{CVaR}_\alpha(L)=
\min_\eta\left[\eta+\frac{1}{1-\alpha}
\sum_i p_i(L_i-\eta)_+\right].
\]

For each candidate threshold \(\eta\) at a canonical leaf-loss atom, the inner
expectation is a box-simplex linear program solved by the exact greedy allocator already
validated in Rounds 432-433. The lower certificate minimizes over distributions using
lower loss endpoints; the upper certificate takes the distributionally worst expectation
of upper endpoint excess before minimizing over \(\eta\). Outward rounding must contain
an independent high-precision reference.

## Preregistered gates

1. reproduce ABI v91 at point ambiguity envelopes for multiple confidence levels;
2. compare proper-envelope lower/upper CVaR with exhaustive feasible-mass enumeration;
3. emit the extremizing mass vector and threshold leaf identity for each endpoint;
4. prove widening ambiguity cannot tighten the CVaR interval;
5. handle equal losses and deterministic threshold ties by leaf identity;
6. reject invalid confidence, stale/mismatched chains, nondimensionless or decreasing
   terminal loss, nonfinite/reversed intervals, malformed ambiguity, and arithmetic
   failure atomically;
7. expose deterministic C17 ABI v98 with no ranking, policy, runtime, hardware, safety,
   action-selection, or execution authority.

## Claim boundary

Passing will prove ambiguity-aware terminal-loss CVaR for supplied finite certificates.
It will not establish empirical coverage, choose an action, certify a controller, or
authorize robot execution.
