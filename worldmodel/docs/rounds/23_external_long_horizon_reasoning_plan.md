# Round 23 External Long-Horizon Structured Reasoning Plan

Date preregistered: 2026-08-09  
Status: **preregistered before implementation or rollout inspection**

## Scientific Question

Can a structured world model trained on the independently published Round 19
Push-T trajectories roll agent and environment state forward autoregressively
under a future action sequence, retaining useful action-conditioned prediction
beyond one step without observing future state or visual data?

## Source And Split

Round 23 reuses the exact pinned `lerobot/pusht_keypoints` revision, file
SHA-256, Apache-2.0 license, 206 episodes, 25,650 frames, and 144/31/31
episode-level train/validation/test split from Round 19. It adds the next agent
state already present in the adjacent source row. No split, episode membership,
or dynamic-subset threshold may change after results are inspected.

## Information Boundary

At rollout start the model receives only:

- current two-dimensional agent state;
- current sixteen-dimensional environment keypoints; and
- a declared sequence of future two-dimensional actions.

It predicts the next agent and environment state, feeds those predictions back
as the next input, and repeats. Recorded future actions are treated as an
exogenous proposed plan. Recorded future agent/environment observations are
used only as held-out targets. They must never enter an autoregressive model
input, normalization statistic, model-selection input, or contact/dynamic
oracle.

This is plan-conditioned prediction, not autonomous action generation.

## Models And Comparators

Two deterministic standardized residual-ridge transition models are composed:

1. agent transition: \((x_t,a_t)\mapsto x_{t+1}-x_t\);
2. environment transition:
   \((x_t,s_t,a_t)\mapsto s_{t+1}-s_t\), using the Round 19 relative-keypoint
   feature family.

The action-ablated comparator uses the same model classes, source episodes,
regularization candidates, fitting code, and rollout code, but removes action
features from both transitions. Persistence holds the initial agent and
environment state for the full horizon. Teacher-forced prediction uses actual
state at each step and is reported only as a diagnostic upper-bound pathway,
never as an autoregressive result.

Ridge pairs are selected using train fits and validation rollouts at horizon
four only. Test data are untouched until selection is frozen.

## Frozen Horizons And Metrics

Horizons are 1, 2, 4, and 8 steps at the declared 10 Hz. Every valid episode
window is used. Report per-coordinate RMSE in source-native units for:

- agent endpoint;
- environment endpoint;
- environment endpoint on windows whose true endpoint differs from the initial
  environment by more than `1e-6` Euclidean norm; and
- all intermediate environment states through each horizon.

Report window/episode counts, error-growth ratios, and the horizon where the
action-conditioned model ceases to beat either frozen comparator. Native units
remain non-SI.

## Action Tests

Two tests probe whether action conditioning is substantive:

1. **shuffled-plan ablation:** deterministically permute complete action
   sequences across compatible horizon-four windows while keeping initial
   state and target fixed;
2. **counterfactual sensitivity:** apply two substantially different recorded
   action sequences to the same initial state and require distinct finite
   predicted futures.

Shuffled-plan degradation supports dependence on action-state alignment, not
causal identification. Counterfactual sensitivity supports intervention-like
model behavior, not real counterfactual truth.

## Automated Acceptance Gates

Round 23 passes only if all gates pass:

1. source identity, schema, temporal continuity, and episode split exactly
   match Round 19;
2. next-agent continuity is exact: each transition target equals the adjacent
   source agent state;
3. rollout audit proves no future observation is read before scoring;
4. at horizons 1, 2, and 4, action-conditioned environment RMSE on all and
   dynamic windows is strictly below both persistence and matched
   action-ablated autoregression;
5. at horizons 1, 2, and 4, action-conditioned agent endpoint RMSE is strictly
   below agent persistence and action-ablated autoregression;
6. horizon-eight results are finite and fully reported whether positive or
   negative; no pass advantage is required at horizon eight;
7. shuffled horizon-four actions increase dynamic environment RMSE by at least
   2% relative to correctly aligned actions;
8. at least 100 frozen counterfactual pairs produce distinct finite environment
   endpoints and none read target states;
9. corrupt sequence continuity, split leakage, missing next agent, non-finite
   action, mismatched horizon, and future-observation injection are refused;
10. selected weights, rollout rows, metrics, and evidence reproduce
   byte-identically in a separate process while Round 19 remains unchanged.

## Claim Boundary

Passing supports bounded open-loop, action-sequence-conditioned structured
prediction on one independent simulated task. It does not establish long-term
stability, causal identification, contact mechanics, closed-loop task success,
novel action planning, physical units, cross-embodiment transfer, real-world
generalization, or hardware safety.

## Planned Artifacts

- extension of `src/lerobot_adapter.py` with exact next-agent targets;
- `src/sequence_dynamics.py`: agent model, window construction,
  autoregressive/teacher-forced rollouts, selection, metrics, and audits;
- `configs/round23_external_long_horizon.json`: frozen horizons and gates;
- `experiments/23_external_long_horizon_harness.py`: Gauntlet;
- `checkpoints/round-23-sequence-dynamics-v0_1.json`: selected models;
- `data/round-23-external-long-horizon.json`: machine evidence;
- `docs/rounds/23_external_long_horizon_reasoning.md`: results and critic.
