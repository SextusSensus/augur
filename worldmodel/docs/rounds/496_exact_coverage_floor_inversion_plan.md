# Round 496 preregistration: exact coverage-floor inversion

## Objective

Invert ABI v159 tests over a preregistered ordered rational grid to identify the
largest coverage floor rejected by the exact one-sided binomial test. This produces
a finite grid-qualified lower confidence floor without pretending to compute an
unrestricted real-valued confidence limit.

## Interface resolution

ABI v159 intentionally accepts only the single floor already preregistered in its
ABI v158 evidence. ABI v160 therefore must not manufacture a sequence of ordinary
v159 requests with post-outcome floor substitutions. Instead, the complete ordered
grid is one content-bound, sealed analysis object created before evaluation. ABI
v160 will reproduce ABI v159's exact upper-tail integer semantics independently for
every sealed point and preserve every result. The original ABI v158 floor remains
recorded as the evidence-generating threshold; grid points have the distinct,
explicit role `presealed_inversion_candidate`.

## Preregistered gates

1. content-bind the ABI v158 replication evidence, significance level, complete
   ordered grid, selected stratum, grid role, sealing identity, and analysis identity
   before any point is evaluated;
2. require strictly increasing, unique, canonical rational grid points in `(0,1)`;
3. evaluate every grid point with the exact ABI v159 binomial-tail semantics while
   keeping the point's role distinct from ABI v159's original-floor role;
4. preserve every grid point, exact tail numerator/denominator, and decision;
5. select the greatest passing floor only when decisions are monotone over the grid;
6. reject skipped points, a grid lacking the sealed pre-outcome role, post-outcome
   grid edits, duplicated points, direction changes, nonmonotone altered results,
   overflow, hidden fields, and aliases;
7. return distinct accepted abstentions for unavailable evidence, insufficient
   trials, no passing grid point, and arithmetic-capacity insufficiency;
8. treat no passing floor as valid negative evidence rather than selecting zero;
9. prove byte-deterministic output under repeated evaluation;
10. expose deterministic C17 ABI v160 while denying continuous optimality,
    sampling assumptions, future coverage, transport, causality, safety, hardware,
    controller, policy, and execution authority.

## Claim boundary

Passing will establish only the greatest preregistered rational grid point supported
by the exact conditional tests. It will not prove a continuous confidence bound or
the sampling assumptions needed for frequentist coverage, and it will not authorize
deployment or physical action.
