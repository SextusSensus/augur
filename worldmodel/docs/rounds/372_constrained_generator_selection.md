# Round 372: containment-constrained generator selection

## Result

**FAIL AT PREREGISTERED FEASIBILITY PREFLIGHT — no ABI v42 candidate is promoted.**

Before implementing a native optimizer, an independent exhaustive oracle enumerated every
allowed zero-, one-, and two-correlated-generator subset for each downstream source set on
the frozen ABI v38 mesh. Each candidate used the two reserved axis boxes, the exact ABI
v35 transition equations, and the frozen ABI v40-defined loss recurrence.

## Authoritative baseline clarification

The refined mesh's ABI v35 certificate is accepted as replay evidence, but acceptance does
not mean every transition is certified. Its transition results are:

- certified transitions: 1 of 7;
- uncertified transitions: 6 of 7;
- ABI v38 `useful`: false.

This is consistent with Round 368, which established physically valid mesh construction
while explicitly reporting that the zero-inflation usefulness threshold remained unmet.

## Exhaustive result

For lineage $(5000,11,101)$, the dynamic-programming oracle has one feasible order-zero
state, two feasible states after order one, and zero after order two. For lineage
$(5001,12,101)$, it has one order-zero state and zero after order one. Consequently no
complete four-generator selection sequence certifies all transitions, and no candidate
can satisfy Round 372's frozen requirement to both certify every transition and lower the
baseline maximum.

The optimizer was deliberately not implemented after this preflight. Implementing an ABI
whose preregistered feasible set is already proven empty would add code without advancing
the scientific claim.

## Interpretation

The two correlated slots plus two independent axis boxes are insufficient for the tested
refined dynamics. This is stronger than Round 371's failure of one heuristic: exhaustive
enumeration shows that no selection policy within the same representation class can meet
the transition constraint. The obstacle is representation capacity/structure, not search
quality.

## Claim boundary

This result proves infeasibility only for the frozen mesh, equations, and four-generator
output class. It does not prove that larger capacity, coupled remainder generators,
template directions, or other structured sets cannot certify the transitions. It makes
no convergence, WCET, hardware-safety, deployment, or execution claim.

