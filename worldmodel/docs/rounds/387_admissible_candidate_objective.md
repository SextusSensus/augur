# Round 387: admissible candidate objective

## Result

**PASS.** ABI v51 ranks only ABI v50 admissible candidates and keeps exact-semantic and
geometric-only rankings separate. It contains no chosen-action or command field.

## Evidence

- exact ranking by ascending cost: `[60, 50]`;
- geometric-only ranking: `[10]`;
- equal-cost exact tie: `[50, 60]` by candidate ID;
- score storage permutation produces byte-identical rankings;
- an empty geometric subclass is valid and explicit;
- rejected, unresolved, missing, duplicate, nonfinite, wrong-unit, and wrong-objective
  score cases fail atomically;
- no runtime, hardware, selection, or execution authority;
- native/C17 suite: 54/54.

Implementation: `native/worldmodel_admissible_ranking.cpp`. Verifier:
`experiments/387_admissible_ranking_harness.py`. Receipt:
`data/round-387-admissible-ranking.json`.

## Meaning

Feasibility and preference remain separate. Objective cost cannot make a rejected or
unresolved candidate rankable, and a lower-cost geometric-only candidate cannot silently
displace the exact-semantic ranking.

## Claim boundary

ABI v51 does not validate the objective, select an action, resolve geometric uncertainty,
command hardware, or authorize motion.

