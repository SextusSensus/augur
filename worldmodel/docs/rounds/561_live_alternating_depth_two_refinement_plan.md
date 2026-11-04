# Round 561 live alternating depth-two refinement: preregistered plan

Status: preregistered  
ABI: v224

## Objective

Continue refinement after ABI v223 applies a profitable ordered pair. Alternate
complete ABI v222 one-step search with ABI v223 depth-two fallback until the declared
leaf budget is exhausted or both complete searches have zero reduction.

## Required gates

1. Consume and byte-replay complete ABI v218 through ABI v223 evidence.
2. Run greedy one-step refinement whenever a positive one-step candidate exists.
3. Invoke depth-two fallback only after a complete zero-reduction one-step attempt and
   with at least two remaining leaf slots.
4. After an applied pair, re-evaluate the realized partition and resume one-step
   search; never reuse stale candidate bounds.
5. Publish every greedy step, every depth-two attempt, budget consumption, predicted
   and realized bounds, and the complete final partition lineage.
6. Require exact prediction/realization equality at every applied split or pair.
7. Stop distinctly on budget, no representable candidate, or a complete joint
   one-step/depth-two zero-reduction frontier; do not call the frontier convergence.
8. Include a construction where one profitable pair unlocks a later profitable
   greedy step, and a construction that ends on a verified joint plateau.
9. Report generated prismatic, revolute, serial, branched, and mixed systems without
   outcome filtering and pass Windows, Linux, sanitizer, installed-SDK, metadata,
   public-header parity, deterministic, and atomic gates.
10. Keep depth-three-and-beyond optimality, universal dominance, exact convergence,
    exact reachability, real containment, calibration, feedback, collision, hardware,
    safety, deployment, runtime, and execution authority false.

## Falsification conditions

The round fails if fallback runs before complete one-step exhaustion, a realized pair
is not used as the next search state, any candidate is omitted, stale bounds are
reused, or a bounded zero-reduction frontier is represented as convergence.

## Claim boundary

Passing will establish deterministic alternation between exhaustive finite one-step
and ordered depth-two midpoint searches under a finite budget. It will not establish
optimality beyond those registered horizons or safe robot execution.
