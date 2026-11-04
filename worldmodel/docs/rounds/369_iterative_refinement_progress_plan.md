# Round 369 preregistration: iterative refinement progress

## Motivation

Round 368 proves that one proposed split can be constructed and replayed, but its valid
fixture remains above a zero-inflation usefulness threshold. The next scientific step is
not to weaken that threshold. It is to perform a bounded sequence of independently
replayed refinements and measure whether each accepted step makes defensible progress.

## Proposed contract

ABI v39 will own a fixed-capacity refinement trace. Starting from an ABI v38-compatible
mesh, each iteration will:

1. recompute ABI v31–v36 evidence for the current mesh;
2. obtain one ABI v37 proposal;
3. construct and replay it with ABI v38 semantics;
4. compare the before/after limiting normalized-inflation evidence; and
5. commit the candidate to local scratch only when the declared progress rule holds.

The trace will record the selected parent, child IDs, before and after limiting metrics,
cell counts, termination reason, and nested evidence hash for every committed step. No
iteration may mutate caller inputs, publish partially rebuilt evidence, or infer
usefulness from cell count alone.

## Frozen progress rule

For finite values $M_k$ and $M_{k+1}$, a step counts as progress only if

$$
M_{k+1} < M_k
$$

under the exact ABI v36 reported metric. Equality, increase, nonfinite comparison,
proposal exhaustion, capacity exhaustion, invalid nested evidence, or repeated mesh
identity terminates without committing that step. Threshold satisfaction and bounded
progress exhaustion are distinct outcomes.

This strict rule is intentionally stronger than accepting any geometrically valid split.
If the present metric cannot decrease because representation boxing dominates, Round 369
must expose that limitation rather than manufacture monotonicity.

## Preregistered gates

1. two or more valid sequential refinements reconstruct and replay from committed scratch;
2. each committed step strictly decreases the declared limiting metric;
3. child tiling and affine containment hold at every trace step;
4. final nested ABI v31–v36 evidence exactly matches an independent replay;
5. threshold satisfaction, no-progress, depth exhaustion, and capacity exhaustion are
   distinct termination reasons;
6. hybrid ambiguity causes atomic nongranting termination;
7. trace IDs, hashes, indices, units, frames, and provenance bind to nested evidence;
8. nonfinite, duplicate, ordering, certificate, capacity, and alias failures are atomic;
9. source permutation and equivalent sign representation preserve the declared trace
   within documented coordinate limits; and
10. deterministic replay, fixed allocation, rollback, package, C17, timing, and authority.

## Claim boundary

Passing would establish bounded iterative progress for the tested physical fixture and
the frozen metric. It would not prove asymptotic convergence, global optimality, all
contact modes, arbitrary dynamics, real-time execution, WCET, hardware safety, deployment,
or action authority.

## Interim preregistered outcome

The first implementation falsifies the strict-decrease hypothesis for the current
independent axis-box reduction. See `369_iterative_refinement_progress_partial.md`.
The gates and strict rule remain frozen; the round is not declared passed. Further work
must improve the representation/proposal mechanism rather than relax the metric.
