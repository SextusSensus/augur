# Round 373 preregistration: minimum transition-feasible generator capacity

## Motivation

Round 372 exhaustively found the four-generator class infeasible. The next question is
not which heuristic chooses four generators, but the minimum correlated-generator budget
that makes every frozen transition certifiable.

## Proposed capacity sweep

For correlated budgets $k=0,1,\ldots,6$, retain two reserved Q/J axis generators and
enumerate all subsets of at most $k$ nonreserved source generators in cell order. For
each candidate, apply the exact ABI v35 residual and successor-budget equations. Dynamic
programming retains nondominated states indexed by selected generator IDs, Q/J lineage
loss, and transition residual budgets.

The primary result is

$$
k_{\min}=\min\{k:\text{a complete certified sequence exists}\}.
$$

If no sequence exists through $k=6$, the round must report infeasibility rather than
silently increasing the eight-generator source limit.

## Preregistered gates

1. the $k=2$ result reproduces Round 372 infeasibility;
2. every enumerated subset and transition matches an independent brute-force oracle;
3. feasibility is monotone in $k$ when unused correlated slots are permitted;
4. the first feasible $k$ certifies all seven frozen transitions;
5. among first-feasible sequences, minimum ABI v40-defined maximum and frozen tie breaks
   are independently reproduced;
6. hybrid ambiguity remains an atomic abstention;
7. capacity, predecessor, generator, coefficient, frame, unit, and provenance binding;
8. duplicate, impure remainder, nonfinite, certificate, source-capacity, and alias failures;
9. source permutation and allowed sign representation preserve $k_{\min}$; and
10. deterministic replay, fixed allocation, rollback, package, C17, timing, and authority.

## Decision rule

Round 373 passes only if it identifies and independently verifies a finite $k_{\min}$
within the existing eight-generator source capacity, or rigorously establishes that none
exists through six. A later ABI may change public capacity only after this measurement.

## Claim boundary

Passing establishes a minimum for one frozen mesh and representation family, not a
universal robotics capacity, globally minimal reachable-set representation, convergence,
WCET, hardware safety, deployment, or execution authority.

## Corrected outcome

The sweep over independently initialized sets was not a valid raw-capacity measurement.
Full-lineage reconstruction with compatible pure-axis merging succeeds within eight
slots. See `373_minimum_generator_capacity.md`. The next round promotes that corrected
construction without changing ABI v38 historically.
