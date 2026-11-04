# Round 36 Mechanism-Held-Out Velocity Selection Plan

Date preregistered: 2026-08-09  
Status: **preregistered before implementation or Round 36 result inspection**

## Question

Can leave-one-source-friction-out selection prevent the residual interpolation
failure observed in Round 35 while retaining meaningful gains over physics?

## Frozen selection protocol

Use the exact Round 34 dataset and Round 35 nine-feature physics-residual model.
Candidate ridges are `[1e-8, 1e-6, 1e-4, 1e-2, 1, 100, 10000]`; residual
blends are `[0.10, 0.25, 0.50, 0.75, 1.0]`.

For each candidate and each source-fit friction level, fit on the other four
frictions and score on the excluded friction. Record hybrid RMSE, physics RMSE,
and their ratio. Select the candidate with the smallest worst-fold ratio,
breaking ties by smaller blend then larger ridge. After selection, fit exactly
one final model with those hyperparameters on all source-fit episodes.

The source-selection split does not choose hyperparameters. It is a first
untouched mechanism-balanced audit. Source calibration independently grants
authority. External interpolation remains completely untouched until final
evaluation.

## Frozen gates

1. exact Round 34/35 dataset and evidence lineage with prior files unchanged;
2. every candidate has exactly five disjoint held-friction folds, each fold
   trains on four friction levels and validates only the fifth;
3. selected hyperparameters exactly minimize worst fold hybrid/physics ratio;
4. final checkpoint uses the selected controls and all source-fit episodes only;
5. source-selection hybrid RMSE is at least 10% below physics;
6. source-calibration hybrid RMSE is at least 10% below physics, granting
   authority, with at least 95% valid coverage;
7. external interpolation has at least 80% valid coverage, hybrid RMSE is no
   worse than physics, and at least 20% below persistence;
8. support, speed containment, validity consumer enforcement, identity binding,
   and strict malformed/injection refusals all hold;
9. inference and validity read no target, descriptor, regime label, friction,
   or future telemetry;
10. folds, checkpoint, decisions, metrics, refusals, and evidence reproduce
    byte-identically in another process while prior evidence remains unchanged.

## Claim boundary

Passing supports learned partial velocity forecasting under short-horizon
friction interpolation in the Round 34 simulation. It does not support arbitrary
mechanism extrapolation, long horizons, actions, hardware, safety, or cross-
robot generalization.

## Planned artifacts

- `src/robust_velocity_selection.py`;
- `configs/round36_mechanism_heldout_velocity.json`;
- `checkpoints/round-36-mechanism-robust-velocity-v0_1.json`;
- `experiments/36_mechanism_heldout_velocity_harness.py`;
- `data/round-36-mechanism-heldout-velocity.json`;
- `docs/rounds/36_mechanism_heldout_velocity.md`.
