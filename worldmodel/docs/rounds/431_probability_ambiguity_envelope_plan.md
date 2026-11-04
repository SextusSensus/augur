# Round 431 preregistration: exact probability-ambiguity envelope

## Motivation

ABI v88 currently assigns one exact rational probability mass to each scenario-tree
leaf. That is appropriate for exact arithmetic but too strong as an epistemic claim:
finite physical evidence generally identifies a set of plausible masses, not one known
distribution. Before distributionally robust risk can be computed, this uncertainty
must be represented explicitly and checked against the probability simplex.

## Objective

Bind a validated ABI v88 exact scenario measure to rational lower and upper mass bounds
for every canonical leaf, producing a finite ambiguity set

\[
\mathcal P = \left\{p:\; \ell_i \le p_i \le u_i,\quad
\sum_i p_i = 1\right\}.
\]

The exact ABI v88 mass must lie inside each interval. Feasibility requires

\[
\sum_i \ell_i \le 1 \le \sum_i u_i,
\]

evaluated with checked integer arithmetic after conversion to a common denominator.

## Preregistered gates

1. reproduce singleton, point-mass, proper interval, and boundary-feasible ambiguity sets;
2. prove leaf-order permutation invariance after canonicalization by transition identity;
3. verify the exact parent measure lies inside every declared interval;
4. reject empty simplex intersections, reversed/out-of-range bounds, duplicate/missing
   leaves, stale parent identity, denominator overflow, and hidden tail data atomically;
5. expose the common-denominator lower/upper envelope needed by later robust expectation
   and CVaR optimization;
6. expose deterministic C17 ABI v95 with no policy, ranking, runtime, hardware, safety,
   action-selection, or execution authority.

## Claim boundary

Passing will prove algebraic consistency of a supplied probability ambiguity set. It
will not show that the bounds have empirical coverage; that requires a separately
preregistered calibration procedure and held-out physical evidence.
