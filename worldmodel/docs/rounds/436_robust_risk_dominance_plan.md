# Round 436 preregistration: ambiguity-aware risk dominance

## Objective

Compare two valid ABI v99 robust candidate-risk contexts under shared physical and
semantic conditions. Chance admissibility uses the robust possible-violation upper bound,
not the nominal ABI v90 probability.

For a declared quantity \(q\) and exact limit \(n/d\), candidate \(A\) is admissible only
when

\[
P^{possible,+}_{A,q}\le n/d.
\]

Among admissible candidates, A strictly dominates B only when

\[
E_A^+<E_B^-\quad\land\quad CVaR_A^+<CVaR_B^-.
\]

Equality, overlap, or crossed criteria remain indeterminate.

## Preregistered gates

1. reproduce A/B dominance, overlap, crossed, exact tie, and all robust chance outcomes;
2. prove antisymmetry under candidate swapping;
3. prove nominally admissible but ambiguity-robustly inadmissible candidates abstain;
4. reject mixed semantics/body/action-space/clock/confidence/denominator, duplicate
   candidates or trees, stale contexts, nonfinite intervals, and rational overflow
   atomically;
5. expose deterministic C17 ABI v100 and package metadata;
6. retain no policy, runtime, hardware, safety, action-selection, or execution authority.

## Claim boundary

Passing will prove conservative pairwise comparison over supplied robust contexts. It
will not establish empirical coverage, generate candidates, train a policy, certify a
controller, or command a robot.
