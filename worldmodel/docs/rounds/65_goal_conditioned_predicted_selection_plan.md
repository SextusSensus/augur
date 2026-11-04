# Round 65 Goal-Conditioned Predicted Selection Plan

Date preregistered: 2026-08-09  
Status: **preregistered before fitting or inspecting model predictions**

## Hypothesis

A compact learned physical outcome model, selected only by source-context
cross-validation, can predict displacement, contact, and impulse well enough to
recover the diverse Round 64 target-conditioned choices under untouched
interpolation friction.

## Separation of responsibilities

The model receives only deployable physical state and action fields:

`robot_position[2], object_position[2], object_velocity[2], action_velocity[2], duration`.

It does not receive friction, role, context identity, target outcome, oracle
utility, or goal. It predicts `dx`, contact probability, and impulse. The frozen
Round 64 objective then evaluates those predictions for an explicit goal.

## Frozen training and selection

- training/model-selection source: 35 Round 63 calibration trials;
- external evaluation: 21 untouched interpolation-friction trials;
- selection: leave-one-calibration-context-out cross-validation;
- candidates: polynomial degree `{1,2}`, ridge
  `{0.001,0.01,0.1,1,10}`, contact threshold `{0.25,0.5,0.75}`;
- continuous heads: standardized ridge for `dx` and `log1p(J/0.20 N*s)`;
- contact head: standardized ridge-logistic classifier;
- candidate ordering: mean normalized goal regret, then top-action error,
  degree, larger ridge, and threshold;
- final checkpoint: refit the selected candidate on all 35 source trials.

No candidate is selected using interpolation outcomes.

## Frozen metrics and gates

1. exact Round 63/64 hashes, schemas, 35/21 split, six goals, seven actions,
   and exact nine-field feature order;
2. no friction, role, context ID, goal, target, oracle utility, or future result
   enters model features; objectives remain outside the model;
3. exact leave-one-context-out candidate enumeration and deterministic winner;
4. final checkpoint fits all and only the 35 calibration trials;
5. calibration/unseen top-action accuracy >=`0.75/0.60`;
6. calibration/unseen mean normalized regret <=`0.15/0.25`, maximum regret
   <=`0.50/0.75`, and pairwise utility ordering >=`0.80/0.70`;
7. calibration/unseen displacement RMSE improves at least `50%/30%` over the
   zero-displacement baseline; impulse RMSE improves at least `20%/10%` over
   the source-mean baseline;
8. calibration/unseen contact balanced accuracy >=`0.80/0.70`; all predicted
   probabilities, impulses, displacements, and utilities are finite/bounded;
9. wrong fields/order/identity, nonfinite input, excessive action, negative
   duration/ridge, missing action/goal, target injection, and friction injection
   refuse;
10. checkpoint, selection trace, predictions, decisions, metrics, and refusals
    reproduce in a child process while Round 63/64 remain unchanged.

## Claim boundary

Passing accepts one-step goal-conditioned action selection from learned
physical predictions on this matched simulation and untouched friction. It does
not establish multi-step planning, online control, hardware transfer, safety,
or general environmental understanding.

## Planned artifacts

- `src/physical_outcome_model.py`;
- `configs/round65_goal_conditioned_predicted_selection.json`;
- `checkpoints/round-65-physical-outcome-model-v0_1.json`;
- `experiments/65_goal_conditioned_predicted_selection_harness.py`;
- `data/round-65-goal-conditioned-predicted-selection.json`;
- `docs/rounds/65_goal_conditioned_predicted_selection.md`.
