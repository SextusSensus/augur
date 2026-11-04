# Round 387 preregistration: admissible candidate objective

## Objective

Apply a declared finite scalar objective only to ABI v50 admissible candidates, producing
separate canonical rankings for exact-semantic and geometric-only admissibility without
selecting or executing an action.

## Rules

1. rejected and unresolved IDs are not rankable;
2. every scored ID must appear in exactly one admissible partition;
3. exact and geometric-only rankings remain separate;
4. minimize a finite dimensioned scalar cost;
5. ties are broken by candidate ID after exact IEEE-754 equality;
6. output contains ordered lists and costs, but no chosen-action field.

## Gates

1. exact and geometric ranking fixtures;
2. rejected/unresolved score injection fails atomically;
3. missing or duplicate admissible scores fail atomically;
4. nonfinite cost and unit mismatch fail atomically;
5. exact ties use candidate-ID ordering;
6. score storage permutation produces byte-identical rankings;
7. action space, partition evidence, provenance, objective ID, and unit bind;
8. empty admissible sub-class is valid and explicit;
9. output grants no selection or execution authority;
10. deterministic fixed allocation, package/C17 surface, and timing disclosure.

## Claim boundary

Passing establishes ranking among already admissible candidates only. It does not validate
the objective, select an action, resolve geometric-only uncertainty, or authorize motion.

