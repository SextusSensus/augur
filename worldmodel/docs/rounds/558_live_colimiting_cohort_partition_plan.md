# Round 558 live co-limiting-cohort partition: preregistered plan

Status: preregistered  
ABI: v221

## Objective

Generalize ABI v220 from one limiting leaf per step to a deterministic cohort round:
identify every leaf whose actuator ratio is equal to the current global maximum within
the registered eight-ULP comparison, then split as many co-limiting leaves as the
remaining budget permits. This directly addresses the sealed case where refining only
one tied cohort leaves the global bound unchanged.

## Required gates

1. Consume and byte-replay complete ABI v218, v219, and v220 source evidence.
2. Form the co-limiting set using one registered eight-ULP rule; publish exact ratios
   as well as cohort membership and do not silently widen other comparisons.
3. Order the cohort by limiting actuator, limiting joint, leaf identity, scaled
   coordinate width, coordinate joint, and position before velocity.
4. If the remaining budget is smaller than the cohort, split the deterministic prefix
   and publish that the cohort round is incomplete.
5. Preserve representable closed midpoint children, complete source coverage, ABI
   v217 leaf evaluation, shared ABI v215 actuator arithmetic, and one exposure update.
6. Publish pre/post global bounds, cohort size, completed members, unresolved members,
   and limiting-witness changes for every cohort round.
7. Re-run the Round 556/557 plateau and determine whether completing the tied cohort
   reaches the known four-leaf improvement without claiming universal superiority.
8. Compare equal budgets over generated prismatic, revolute, serial, branched, and
   mixed systems and retain improved/equal/regressed outcomes without filtering.
9. Pass warning-clean Windows/Linux, installed C consumer, metadata, public-header
   parity, deterministic, atomic-failure, ASan, and UBSan gates.
10. Keep optimality, universal dominance, exact convergence, exact reachability, full
    correlation, real containment, calibration, feedback, collision, hardware,
    safety, deployment, runtime, and execution authority false.

## Falsification conditions

The round fails if a non-co-limiting leaf enters ahead of a registered cohort member,
an incomplete cohort is hidden, the cover opens a gap, exposure is advanced per leaf,
or favorable comparisons are selectively reported.

## Claim boundary

Passing will establish a deterministic finite cohort-refinement heuristic and show
whether it resolves the registered tied-maximum plateau. It will not establish an
optimal adaptive partitioner or permission to execute on hardware.
