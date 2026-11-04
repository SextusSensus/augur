# Round 71 Factorized Balanced Transition Model Plan

Date preregistered: 2026-08-09  
Status: **preregistered before fitting**

## Hypothesis

Independently selected physical heads and equal context-depth training weight
will satisfy the unchanged Round 70 authority gates without adding depth,
context, friction, role, or task metadata to inference.

## Frozen weighting

For each training fold, partition rows by `(context_id, depth)`. Give every
stratum equal total weight, every row within a stratum equal weight, then
normalize row weights to mean one. The same rule is used for final all-source
fitting. Depth and context determine training weights only; they are absent from
the nine-field deployed input.

## Frozen factorization and selection

Four independently standardized heads share only the input schema:

- position residual x/y: polynomial ridge;
- next velocity x/y: polynomial ridge;
- `log1p(impulse/0.20 N*s)`: polynomial ridge;
- contact probability: polynomial ridge-logistic plus threshold.

For each regression head, enumerate degree `{1,2}` and ridge
`{0.01,0.1,1,10}`. For contact, additionally enumerate thresholds
`{0.25,0.5,0.75}`. Use five leave-one-source-context-out folds. Select each head
by its worst depth-specific normalized error (or contact error), then mean depth
error, degree, larger ridge, and threshold. Refit each winner on all 1,995
balanced source rows.

## Frozen gates

The exact Round 70 gates remain in force:

1. lineage, schemas, split, depths, units, actions, and nine features;
2. exact per-head candidate enumeration and held-context source-only selection;
3. final independently selected heads fit all source rows and provide complete
   recursive outputs;
4. 100% calibration and >=70% unseen support at every depth;
5. position improvement >=`60%/40%` calibration/unseen at every depth;
6. velocity improvement >=`40%/20%` at every depth;
7. impulse improvement >=`30%/15%` at every depth;
8. contact balanced accuracy >=`0.85/0.75` at every depth; finite outputs;
9. exact balanced weights plus strict checkpoint/input/identity/injection/
   unsupported-inference refusals;
10. heads, support, traces, metrics, predictions, refusals, and identities
    reproduce while upstream stays unchanged.

## Claim boundary

Passing accepts complete one-transition recursive-state authority and permits a
subsequent learned planning audit. It does not itself accept planning, policy,
hardware, safety, or deployment.

## Planned artifacts

- `src/factorized_transition_model.py`;
- `configs/round71_factorized_balanced_transition_model.json`;
- `checkpoints/round-71-factorized-transition-model-v0_1.json`;
- `experiments/71_factorized_balanced_transition_model_harness.py`;
- `data/round-71-factorized-balanced-transition-model.json`;
- `docs/rounds/71_factorized_balanced_transition_model.md`.
