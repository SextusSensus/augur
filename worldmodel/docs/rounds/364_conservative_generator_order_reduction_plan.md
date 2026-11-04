# Round 364 preregistration: conservative generator order reduction

## Motivation

ABI v33 adds one curvature generator at each transition. Its fixed four-generator
capacity is therefore exhausted on longer partitions. Round 364 will define a bounded
order-reduction operation that preserves selected correlated generators and boxes the
discarded remainder conservatively.

## Frozen rule

An input set may contain at most eight generators; the ABI v34 output capacity is four.
If the input already has at most four generators, reduction is the exact identity. For
larger inputs, rank each generator with the dimensionless score

$$
s_i=(g_{Qi}/q_*)^2+(g_{Ji}/j_*)^2,
$$

where the caller preregisters finite positive velocity and acceleration scales $q_*$
and $j_*$. Larger scores rank first and exact ties are broken by smaller generator ID.
This avoids the dimensionally invalid operation of adding squared velocity directly to
squared acceleration. Preserve the first two ranked, named generators exactly. For
discarded generators $g_i=(g_{Qi},g_{Ji})$, add two freshly identified axis generators
axis-aligned remainder generators

$$
r_Q=(\sum_i|g_{Qi}|,0)^T,\qquad
r_J=(0,\sum_i|g_{Ji}|)^T.
$$

This contains every discarded-generator corner and reproduces the original coordinate
interval hull exactly, but loses internal correlation. Remainder IDs must be nonzero,
distinct, and disjoint from source IDs. No data-dependent scale tuning is permitted
after sealed evaluation begins.

ABI v34 is a conservative set-reduction certificate layered on a replayed ABI v32
partition certificate. It does **not** claim that independently reduced adjacent cells
satisfy ABI v33's exact shared-generator transition witness. The physical transaction
remains proposal-only and fused evidence is published only after the complete batch
and nested certificate replay succeed.

## Preregistered gates

1. identity reduction when generator count is within capacity;
2. independent enclosure of all discarded-generator corners;
3. preservation of selected shared coefficients;
4. deterministic norm ranking and ID tie-breaking;
5. impossible-corner loss measured and reported, not hidden;
6. downstream hybrid ambiguity atomic abstention;
7. generator/set/cell/frame/unit/provenance binding;
8. capacity/nonfinite/duplicate/alias atomic failure;
9. source-array permutation and generator-sign representation invariance, with the
   coordinate-dependence limit tested and disclosed;
10. rollback, replay, allocation, package, C17, timing, and authority.

## Claim boundary

Passing will establish conservative fixed-order reduction, not optimal reduction,
minimal volume, preservation of all correlations, general zonotope containment,
ABI v33 transition preservation, covariance under rotations mixing velocity and
acceleration coordinates, global trajectory existence, WCET, hardware safety,
deployment, or authority.
