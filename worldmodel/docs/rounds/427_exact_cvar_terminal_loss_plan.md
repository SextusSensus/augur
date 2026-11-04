# Round 427 preregistration: exact CVaR of terminal loss

## Objective

Derive conservative value-at-risk and conditional value-at-risk intervals for the
dimensionless terminal-loss quantity only, using exact ABI v88 probabilities and ABI v89
leaf loss intervals.

## Mathematical boundary

CVaR aggregation requires comparable scalar outcomes. Physical quantities with different
SI dimensions must not be summed or ordered together. Round 427 therefore accepts only
`WM_OUTCOME_TERMINAL_LOSS`, whose SI exponent vector is zero.

For confidence \(\alpha=a/b\), use exact rational probability mass and the Rockafellar-
Uryasev form

\[
\operatorname{CVaR}_\alpha(L)=
\min_\eta\left[\eta+\frac{1}{1-\alpha}\mathbb E(L-\eta)_+\right].
\]

Lower and upper loss endpoints are solved separately with deterministic leaf ordering
and outward-rounded arithmetic. VaR interval endpoints must be induced by exact cumulative
mass crossing \(\alpha\), not floating-point probability comparisons.

For a discrete distribution, VaR uses the lower-quantile convention: the smallest loss
whose exact cumulative probability is at least \(\alpha\). Equality at an atom therefore
selects that atom. The Rockafellar-Uryasev objective is evaluated at every distinct leaf
loss endpoint; its minimum defines CVaR. Ties are ordered by `(loss_bits, leaf_id)` but
identical loss values have identical objective values.

## Gates

1. derive VaR and CVaR bounds at multiple exact confidence levels on unequal leaf masses;
2. contain an independent exact-rational/high-precision reference;
3. preserve leaf permutation identity and tied-loss determinism;
4. reject dimensional quantities, \(\alpha\notin(0,1)\), rational overflow, stale parent
   identities, nonfinite loss bounds, and physically abstaining parents atomically;
5. prove CVaR bounds are no smaller than the corresponding expected terminal-loss bounds;
6. prohibit action ranking, runtime, hardware, safety, and execution authority;
7. expose deterministic C17/package ABI v91 and pass the full dependency suite.

## Claim boundary

Passing proves tail-risk arithmetic for supplied, dimensionless terminal-loss intervals.
It does not calibrate probabilities or losses, compare actions, or establish safe control.
