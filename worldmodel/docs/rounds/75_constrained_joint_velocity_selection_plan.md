# Round 75 Constrained Joint Velocity Selection Plan

Date preregistered: 2026-08-09  
Status: **preregistered before enumeration or unseen evaluation**

## Hypothesis

The Round 74 transfer gain can be retained without its source degradation when
regime scales are selected jointly and source-depth preservation is enforced as
a feasibility constraint rather than checked after independent selection.

## Frozen search

Enumerate the Cartesian product `{0.25, 0.50, 0.75, 1.00}^5` in canonical
Round 72 regime order: exactly 1,024 scale vectors. For each vector, adapt the
frozen Round 73 velocity by

`v_next = v_current + alpha_regime (v_73 - v_current)`.

A vector is feasible only when its aggregate source velocity RMSE at each depth
is no more than 5% above frozen Round 73. Among feasible vectors, minimize:

1. worst velocity RMSE ratio across populated source `(context, depth)` strata;
2. mean source-stratum ratio;
3. maximum aggregate source-depth ratio;
4. negative mean scale (prefer less intervention);
5. the canonical scale tuple lexicographically.

If no vector is feasible, refuse to produce a deployable adapter. The unseen
split is read only after the unique source-selected vector and selection digest
are frozen.

## Frozen model boundary

Reuse the strict Round 74 convex adapter over the exact Round 73 checkpoint.
Position, impulse, contact, router, temporal state, support, and all ordinary
authority thresholds remain unchanged. No depth, context, role, friction,
goal, utility, action name, or future outcome enters deployed inference.

## Frozen gates

1. exact Round 67 and Round 72-74 lineage, checkpoint identity, equation, grid,
   regime order, units, schema, and complete outputs;
2. exactly 1,024 unique vectors are enumerated and the selected vector exactly
   matches the preregistered feasible ranking;
3. selected source aggregate velocity RMSE degradation is at most 5% at every
   depth and at least one feasible vector exists;
4. no unseen target participates in enumeration, feasibility, ranking, or
   tie-breaking; no forbidden inference feature is read;
5. unchanged position improvement `60%/40%` calibration/unseen at every depth,
   with exact Round 73 position outputs;
6. unchanged velocity improvement `40%/20%` at every depth;
7. unchanged impulse improvement `30%/15%`, exact Round 73 impulse outputs;
8. unchanged contact balanced accuracy `0.85/0.75`, exact Round 73 contact
   outputs, finite bounded complete predictions;
9. unseen depth-2 velocity RMSE improves at least 10% over Round 73 and every
   velocity component lies between persistence and Round 73;
10. empty feasible set, missing/duplicate vector, invalid scale/order,
    altered base identity, malformed temporal state, metadata injection,
    incomplete output, and unsupported inference refuse; the audit reproduces
    in-process and in a child process while upstream remains unchanged.

## Claim boundary

Passing accepts teacher-forced observable-history conditional transition
authority on this frozen simulated benchmark. It does not accept autonomous
closed rollout, planning, policy, real hardware, safety, or deployment.

## Planned artifacts

- `src/constrained_velocity_selection.py`;
- `configs/round75_constrained_joint_velocity_selection.json`;
- `checkpoints/round-75-constrained-velocity-residual-v0_1.json`;
- `experiments/75_constrained_joint_velocity_selection_harness.py`;
- `data/round-75-constrained-joint-velocity-selection.json`;
- `docs/rounds/75_constrained_joint_velocity_selection.md`.
