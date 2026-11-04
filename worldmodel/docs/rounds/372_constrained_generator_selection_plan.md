# Round 372 preregistration: containment-constrained generator selection

## Motivation

Round 371 showed that lexicographic lineage priority sacrifices successor residual
budgets. ABI v42 will treat generator selection as a small bounded combinatorial problem:
choose the preserved correlated subset that remains transition-feasible and minimizes
declared lineage loss.

## Proposed optimizer

For each downstream set with at most eight source generators, enumerate every subset of
zero, one, or two nonreserved correlated generators. For each subset:

1. box all unselected absolute Q/J radii into the two reserved axes;
2. compute exact predecessor transition residuals using the frozen ABI v35 equations;
3. reject candidates whose successor boxes do not contain those residuals;
4. compute the resulting ABI v40-defined prefix loss; and
5. choose minimum loss, then maximum matched lineage count, then lexicographically smaller
   selected generator-ID tuple.

Order-zero sets retain ABI v34. Candidate decisions proceed in cell order because a
selected predecessor changes the next transition residual. The search is bounded by
$1+6+\binom{6}{2}=22$ subsets per set when two slots are reserved.

## Preregistered gates

1. order-zero results exactly equal ABI v34;
2. exhaustive subset enumeration matches an independent oracle;
3. every committed downstream subset satisfies transition containment;
4. selected subsets minimize candidate prefix loss under the frozen tie breaks;
5. the frozen ABI v38 boundary fixture lowers ABI v40-defined maximum versus ABI v34;
6. hybrid ambiguity remains an atomic abstention;
7. predecessor order, generator IDs, coefficients, frames, units, and provenance bind;
8. no feasible subset, duplicate, impure remainder, nonfinite, certificate, capacity, and
   alias cases fail atomically or return a distinct nongranting infeasibility outcome;
9. source permutation and allowed sign representations preserve set-indexed decisions; and
10. deterministic replay, fixed allocation, rollback, package, C17, timing, and authority.

## Decision rule

Round 372 passes only if all candidate transitions remain certified and the frozen
boundary fixture's maximum is strictly lower than ABI v34's. If no feasible improving
sequence exists within four generators, the round records that negative result without
increasing capacity or changing the fixture.

## Claim boundary

Passing would establish a bounded locally optimal selection under one frozen recurrence
and transition contract. It would not establish global reachable-set optimality,
iterative convergence, arbitrary dimension, WCET, hardware safety, deployment, or
execution authority.

## Preregistered outcome

The exhaustive preflight found the feasible set empty at the frozen four-generator
capacity, so no ABI v42 implementation is promoted. See
`372_constrained_generator_selection.md`. The decision rule is not weakened.
