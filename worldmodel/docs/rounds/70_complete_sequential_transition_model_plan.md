# Round 70 Complete Sequential Transition Model Plan

Date preregistered: 2026-08-09  
Status: **preregistered before model fitting**

## Hypothesis

A full-state action-conditioned model trained across depth-0/1/2 source
branches can predict complete next object state, contact, and impulse while
covering recursive calibration and untouched-friction inputs.

## Frozen model contract

Input remains the exact nine deployable fields:

`robot position[2], object position[2], object velocity[2], action velocity[2], duration`.

Outputs are:

- next object position x/y (`m`);
- next object velocity x/y (`m/s`);
- force-bearing contact probability/event;
- normal impulse (`N*s`).

Continuous heads use standardized polynomial ridge residuals: next position is
modeled relative to current position, next velocity directly, and impulse as
`log1p(J/0.20 N*s)`. Contact uses ridge-logistic classification. Contact-overlap
inputs are valid training states and are not rejected.

## Frozen split and selection

- source: all 1,995 calibration branches from Round 67 depths 0–2;
- external: all 1,197 interpolation-friction branches, untouched until final;
- selection: leave-one-calibration-context-out cross-validation;
- candidates: degree `{1,2}`, ridge `{0.01,0.1,1,10}`, contact threshold
  `{0.25,0.5,0.75}`;
- winner ordering: worst normalized position/velocity/impulse error and contact
  error, then mean normalized error, degree, larger ridge, threshold;
- final checkpoint: refit winner on all and only 1,995 source branches.

No friction, role, context identity, depth, goal, utility, or target enters the
model features.

## Frozen gates

1. exact Round 65/67/68/69 lineage, feature/output schemas, 1,995/1,197 split,
   depths, units, and action bounds;
2. exact 24-candidate, five-fold held-context selection with no external reads;
3. final checkpoint fits all and only source branches and provides every Round
   69 required recursive output;
4. source-only support envelope covers 100% calibration and >=70% unseen
   branches at each depth;
5. calibration/unseen next-position RMSE improves >=`60%/40%` over persistence
   at every depth;
6. calibration/unseen next-velocity RMSE improves >=`40%/20%` over velocity
   persistence at every depth;
7. calibration/unseen impulse RMSE improves >=`30%/15%` over the source-mean
   baseline at every depth;
8. calibration/unseen contact balanced accuracy >=`0.85/0.75` at every depth;
   all predictions finite/bounded;
9. wrong feature/output order/identity, nonfinite state, excessive action,
   negative duration/ridge, target/friction/goal/depth injection, incomplete
   checkpoint, and unsupported inference refuse;
10. checkpoint, support, selection trace, depth metrics, predictions, refusals,
    and identities reproduce while all upstream artifacts remain unchanged.

## Claim boundary

Passing accepts complete one-transition recursive-state authority on the matched
tree and unseen friction. It authorizes a subsequent learned planning audit, not
planning itself, execution, hardware, safety, or deployment.

## Planned artifacts

- `src/sequential_transition_model.py`;
- `configs/round70_complete_sequential_transition_model.json`;
- `checkpoints/round-70-sequential-transition-model-v0_1.json`;
- `experiments/70_complete_sequential_transition_model_harness.py`;
- `data/round-70-complete-sequential-transition-model.json`;
- `docs/rounds/70_complete_sequential_transition_model.md`.
