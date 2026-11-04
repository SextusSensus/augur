# Round 426 preregistration: exact expected-cost and chance bounds

## Objective

Combine an exact ABI v88 leaf measure with its identity-bound ABI v89 dimensioned outcome
certificate to derive conservative expected-cost intervals and possible/certain chance-
violation probability bounds for each quantity kind.

## Mathematics

For exact leaf probability \(p_\ell=n_\ell/d_\ell\) and cost interval
\([c^-_\ell,c^+_\ell]\), derive

\[
\mathbb E[C] \in
\left[\sum_\ell p_\ell c^-_\ell,
      \sum_\ell p_\ell c^+_\ell\right].
\]

For derived possible and certain violation indicators \(v^p_\ell,v^c_\ell\), derive

\[
P_{certain}=\sum_\ell p_\ell v^c_\ell,
\qquad
P_{possible}=\sum_\ell p_\ell v^p_\ell,
\qquad
P_{certain}\le P_{possible}.
\]

Probability sums remain exact rationals. Floating-point cost products must use outward
rounding to preserve conservative lower and upper bounds.

## Gates

1. derive all six expected-cost intervals from three unequal exact leaf masses;
2. derive exact possible/certain violation rational bounds and their ordering;
3. prove outward-rounded bounds contain an independent high-precision reference;
4. preserve quantity and leaf permutation identity;
5. reject stale measure/outcome identity, incomplete quantities, nonfinite derived values,
   rational overflow, and physically abstaining parents atomically;
6. prohibit action ranking, CVaR, runtime, hardware, safety, and execution authority;
7. expose deterministic C17/package ABI v90 and pass the full dependency suite.

## Claim boundary

Passing proves conservative aggregation of supplied probabilities and supplied outcome
intervals. It does not validate either input empirically, select an action, or establish
risk-sensitive control.
