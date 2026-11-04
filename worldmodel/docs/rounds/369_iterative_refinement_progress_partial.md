# Round 369 interim result: strict progress hypothesis falsified

## Status

**ACTIVE — the preregistered round has not passed.** ABI v39 compiles and executes its
bounded transactional loop, but the current physical fixture falsifies gates 1 and 2:
the first valid ABI v38 split increases rather than decreases the frozen ABI v36 global
maximum. No step is committed, as required by the preregistered strict progress rule.

## Observed result

For the canonical five-generator derivative-risk fixture,

$$
M_0=1.501375001991784\times10^{-8},\qquad
M_1=2.0020937586836282\times10^{-8}.
$$

ABI v39 returns `NO_PROGRESS`, records one attempted and zero committed steps, preserves
the original eight-cell mesh, and publishes no fused evidence. The candidate split is
geometrically and physically replayable; it simply does not satisfy the metric-improvement
claim.

The same approximately one-third increase occurs for 5, 6, and 7 source generators and
derivative-risk radii from $10^{-8}$ through $10^{-4}$. Four-generator fixtures have
zero representation loss and therefore no proposal. Eight-generator fixtures exhaust
the bounded construction capacity. This parameter sweep makes the failure unlikely to
be a single-fixture numerical accident.

## Why bisection can worsen the metric

ABI v36 uses

$$
E_Q^+=E_Q+wE_J+\Delta_Q,\qquad E_J^+=E_J+\Delta_J.
$$

Bisection reduces the transport term $wE_J$, but ABI v34 independently reduces the new
right-child set and introduces another $(\Delta_Q,\Delta_J)$ contribution. In the tested
construction, the fresh boxing loss is larger than the saved transport exposure. Thus
the ABI v37 local objective $wE_J$ is not a sufficient descent surrogate for ABI v36's
global accumulated maximum.

This is a useful negative result: repeated time subdivision alone cannot guarantee
monotone reduction of representation risk when every new boundary triggers independent
axis boxing.

## Implemented evidence machinery

ABI v39 currently provides fixed-capacity, pointer-free final cells and sets; a typed
per-step trace; ID-indexed child-depth propagation; finite strict before/after comparison;
distinct threshold, no-progress, no-proposal, depth, capacity, and step-limit termination;
atomic scratch commits; and permanently nongranting authority fields. Package 0.39.0 and
its C17 consumer compile under warning-as-error settings; the native layout suite now has
42 tests.

## Required research correction

Round 369 remains open. A credible path to its original gates requires changing the
representation operation, not weakening the progress rule. The next experiment will
compare:

1. exact dynamically shared remainder symbols across adjacent refined cells;
2. deferred reduction across the full refined prefix;
3. structured generators that preserve the curvature-induced $Q$–$J$ correlation; and
4. candidate look-ahead that evaluates the actual ABI v36 global maximum before proposal.

Any replacement must remain bounded, deterministic, conservative, replayable, and
compatible with the independent robot-facing ABI. No convergence claim is made.
