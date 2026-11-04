# Round 371: lineage-preserving generator budget

## Result

**FAIL — the preregistered improvement rule is false on the frozen boundary fixture.**

ABI v41 implements the proposed fixed-capacity policy and embeds unchanged ABI v34 as a
baseline. Order-zero sets use ABI v34 exactly. Downstream sets prioritize generators with
exact predecessor-propagated IDs and coefficients, then fill remaining correlated slots
by ABI v34's dimensionless score and ID tie break. Candidate transition containment and
the ABI v40-defined loss recurrence are recomputed independently because ABI v35 and ABI
v40 intentionally byte-replay ABI v34 certificates.

## Observed outcome

On ABI v38's frozen nine-cell refined mesh, lineage priority changes six downstream
selections. It does not satisfy the preregistered decision rule:

- unchanged ABI v34 comparative maximum: $2.0020937586836282\times10^{-8}$;
- ABI v41 comparative maximum: $3.252843763579537\times10^{-8}$;
- certified candidate transitions: 2 of 7.

Thus the candidate both increases the declared representation-loss metric and breaks five
transition-containment certificates. The round is failed rather than tuning priorities,
fixtures, or metrics after observing the result.

## Interpretation

Temporal lineage and local enclosure compete under a two-correlated-generator budget.
A generator can be exactly continuous yet too small to cover the unmatched residual that
the successor must absorb. Prioritizing continuity without solving that joint allocation
problem discards locally important directions and enlarges remainder boxes. Preserving
more lineage IDs is therefore not itself a physical improvement.

The experiment also exposed a valid edge case: some downstream source sets have more than
four total generators but only one nonreserved correlated candidate because other slots
are curvature or reserved axes. ABI v41 preserves that one candidate and uses the two
required remainder axes rather than inventing a second correlation.

## What remains useful

ABI v41 provides an auditable comparative certificate containing candidate selections,
per-transition residual/budget evidence, candidate loss prefixes, and the unchanged ABI
v34 baseline. It remains experimental and nongranting. Its negative outcome points to a
coupled constrained selection problem rather than lexicographic lineage priority.

## Claim boundary

This round refutes the tested lineage-first heuristic. It does not prove that all
lineage-aware reductions fail. It establishes no optimality, convergence, WCET, hardware
safety, deployment, or execution authority. The project remains active.

