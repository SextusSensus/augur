# Round 24 Multi-Horizon Robustness and Uncertainty Plan

Date preregistered: 2026-08-09  
Status: **preregistered before implementing or inspecting Round 24 results**

## Scientific Question

Can explicit multi-horizon training reduce the autoregressive endpoint drift
measured in Round 23, and can a held-out calibrated uncertainty estimate expose
which structured-state predictions are less reliable?

This round remains reasoning-only: it consumes agent state, environment
keypoints, and proposed actions. It does not consume or generate pixels, video,
depth, point clouds, or 3D scenes.

## Source and Frozen Partitions

Reuse the exact pinned Round 19 LeRobot Push-T keypoint artifact, checksum,
episode continuity, and public test split. The 144 original training episodes
are deterministically partitioned by sorted episode identifier into:

- 120 fit episodes;
- 12 model-selection episodes; and
- 12 uncertainty-calibration episodes.

The existing 31 validation episodes become an external development comparison
only and may not enter the fit, selection, or calibration calculations. The 31
test episodes remain final evaluation only. Episodes may not cross partitions.

## Model Family

For each horizon (h\in\{4,8\}), fit a deterministic standardized residual-ridge
model that predicts the environment endpoint displacement directly:

\[
  \hat{s}_{t+h}=s_t+f_h(x_t,s_t,a_{t:t+h-1}).
\]

Features contain the initial agent/environment geometry and the complete
ordered action sequence. The matched ablation uses the same target, fit rows,
regularization candidates, and code while removing every action feature.
Ridge is selected only on the 12 selection episodes. This is explicit
multi-horizon prediction, not a claim that one transition operator has learned
all intermediate dynamics.

## Uncertainty Method

For each fitted horizon model, compute a sample-specific extrapolation score
from standardized feature-space leverage. On the 12 calibration episodes,
divide each window's endpoint absolute coordinate error by its leverage scale.
Use the finite-sample split-conformal quantile at nominal 90% coverage to form
coordinate-wise intervals on future samples.

Report:

- marginal coordinate coverage;
- complete-endpoint coverage (all 16 coordinates simultaneously), as a stricter
  diagnostic with no 90% guarantee;
- mean and median interval half-width;
- Spearman association between predicted half-width and realized endpoint
  RMSE;
- coverage and width separately for dynamic windows; and
- coverage under deterministic action-sequence perturbations, clearly labeled
  stress tests rather than target-valid causal interventions.

Calibration data may set quantiles only. Test errors may never set model,
regularization, feature, scale, or interval choices.

## Comparators

At each horizon compare endpoint RMSE against:

1. the frozen Round 23 action-conditioned autoregressive rollout;
2. matched direct action-ablated prediction; and
3. persistence.

Teacher forcing is excluded from the acceptance comparison because it reads
future observations.

## Frozen Acceptance Gates

Round 24 passes only if all gates pass:

1. source checksum, schema, continuity, and original episode splits exactly
   match Rounds 19 and 23;
2. fit, selection, calibration, validation, and test episode sets are mutually
   disjoint and have the frozen counts;
3. the prediction API accepts only initial agent, initial environment, and the
   declared action sequence, with zero future-observation reads;
4. at horizons 4 and 8, the direct action-conditioned model has lower all-window
   and dynamic-window environment endpoint RMSE than its matched action-ablated
   model and persistence;
5. at horizon 8, the direct action-conditioned model has lower all-window and
   dynamic-window endpoint RMSE than the frozen Round 23 autoregressive model;
6. nominal 90% marginal coordinate coverage is at least 87% and at most 100%
   on both calibration and untouched test data at each horizon;
7. predicted uncertainty is finite and nonnegative for every evaluated window,
   and mean test interval width does not decrease from horizon 4 to horizon 8;
8. uncertainty/error Spearman association is reported at both horizons; it is
   diagnostic and is not required to be positive, preventing post-result gate
   relaxation;
9. missing actions, reordered action horizon, non-finite input, future-state
   injection, split overlap, calibration from test, and incompatible model
   horizon are refused;
10. models, metrics, calibration values, refusals, and evidence reproduce
    byte-identically in a separate process, while Round 23 evidence remains
    unchanged.

## Claim Boundary

Passing supports bounded direct multi-horizon structured endpoint prediction
and held-out marginal uncertainty calibration on one simulated task. It does
not establish causal identification, full trajectory accuracy, contact or
force reasoning, arbitrary distribution-shift detection, calibrated joint-state
coverage, autonomous planning, real-world transfer, or hardware safety.

## Planned Artifacts

- `src/multi_horizon_dynamics.py`;
- `configs/round24_multi_horizon_uncertainty.json`;
- `experiments/24_multi_horizon_uncertainty_harness.py`;
- `checkpoints/round-24-multi-horizon-v0_1.json`;
- `data/round-24-multi-horizon-uncertainty.json`; and
- `docs/rounds/24_multi_horizon_uncertainty.md`.
