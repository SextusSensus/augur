# Round 72 Observable Interaction-Regime Model Plan

Date preregistered: 2026-08-09  
Status: **preregistered before routing/population inspection**

## Hypothesis

Separating free motion, closing contact, overlap, lateral clearance, and
nonclosing separation with observable geometry/motion will improve deep-state
transition accuracy without using sequence depth or dataset identity.

## Frozen router

With box half-width `0.040 m`, pusher radius `0.035 m`, duration `dt`,
`gap_x = object_x - 0.040 - (robot_x + 0.035)`,
`lateral_clearance = |object_y-robot_y| - 0.075`, and
`closure = action_x*dt - gap_x`, apply the first matching rule:

1. `lateral_clearance > 0`: `lateral_clear`;
2. `gap_x <= 0`: `overlap`;
3. `action_x <= 0 and object_velocity_x >= 0`: `separating`;
4. `closure > 0`: `closing`;
5. otherwise: `separated_nonclosing`.

The router reads no contact target, depth, friction, role, context, goal, or
utility.

## Frozen specialists

Inherit the exact Round 71 winning hyperparameters and global heads. A regime
receives regression specialists only if it has >=50 source rows across >=4
source contexts. Contact receives a specialist only if those rows also contain
both contact classes; otherwise it uses the global contact head. Specialist
training uses equal total weight per available `(context, depth)` stratum.
Underpopulated regimes use the global fallback and report why.

## Frozen gates

1. exact Round 67/68/69/70/71 lineage, router equations/order, geometry, units,
   inherited head identities, split, schema, and output completeness;
2. every one of 3,192 branches routes exactly once using only nine deployable
   fields and deterministic rules;
3. specialist/fallback choice follows the frozen source population rules, with
   no external target reads or post-outcome retuning;
4. 100% calibration and >=70% unseen support at every depth;
5. unchanged position improvement >=`60%/40%` calibration/unseen per depth;
6. unchanged velocity improvement >=`40%/20%` per depth;
7. unchanged impulse improvement >=`30%/15%` per depth;
8. unchanged contact balanced accuracy >=`0.85/0.75`; finite outputs;
9. wrong geometry/router/head identity, nonfinite input, excessive action,
   metadata injection, unpopulated specialist use, unknown regime, incomplete
   output, and unsupported inference refuse;
10. router, populations, specialists, routes, metrics, predictions, refusals,
    and identities reproduce while upstream remains unchanged.

## Claim boundary

Passing accepts complete observable-regime recursive transition authority and
permits a learned planning audit. It does not itself accept planning, policy,
hardware, safety, or deployment.

## Planned artifacts

- `src/interaction_regime_model.py`;
- `configs/round72_observable_interaction_regime_model.json`;
- `checkpoints/round-72-interaction-regime-model-v0_1.json`;
- `experiments/72_observable_interaction_regime_model_harness.py`;
- `data/round-72-observable-interaction-regime-model.json`;
- `docs/rounds/72_observable_interaction_regime_model.md`.
