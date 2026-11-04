# Round 24 Multi-Horizon Robustness and Uncertainty

Date: 2026-08-09

## Decision

Frozen automated result: **10/10 PASS**  
Scientific interpretation: **prediction improved; marginal calibration accepted;
sample-wise reliability discrimination not demonstrated**  
Project completion: **false**

## What Was Tested

Round 24 reuses the exact pinned LeRobot Push-T structured keypoint source and
untouched 31-episode test split from Rounds 19 and 23. The original 144 training
episodes were frozen into 120 fit, 12 selection, and 12 calibration episodes;
the original 31 validation episodes were excluded from all three stages.

Separate horizon-4 and horizon-8 residual-ridge models predict the environment
endpoint directly from initial agent state, initial environment keypoints, and
the complete ordered action sequence. A matched action-ablated learner removes
all action features. The frozen Round 23 autoregressive learner and persistence
are additional comparators. No future observation or visual field enters the
prediction API.

Uncertainty uses standardized-feature leverage as a sample scale and a finite-
sample 90% split-conformal quantile learned only from the 12 calibration
episodes.

## Endpoint Results

All values are per-coordinate RMSE in source-native, non-SI units.

| Horizon | Direct conditioned | Direct ablated | Persistence | Round 23 autoregressive |
| ---: | ---: | ---: | ---: | ---: |
| 4 all | 8.0331 | 8.3856 | 9.7045 | 8.0544 |
| 4 dynamic | 10.0146 | 10.9374 | 13.4019 | 10.2169 |
| 8 all | 14.5886 | 15.3206 | 18.6382 | 15.0825 |
| 8 dynamic | 16.6538 | 18.3464 | 23.4713 | 17.8264 |

Explicit horizon-8 training reduces all-window error by 3.28% and dynamic error
by 6.58% relative to autoregression. Horizon-4 improvements are smaller: 0.26%
all-window and 1.98% dynamic. This supports horizon-specific endpoint training
as a drift mitigation, not a solution to general long-horizon dynamics.

## Uncertainty Results

| Horizon | Calibration marginal coverage | Test marginal coverage | Complete test endpoint coverage | Mean test half-width | Width/error Spearman |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 90.01% | 89.70% | 68.88% | 12.8317 | -0.0534 |
| 8 | 90.01% | 89.71% | 66.42% | 23.2761 | -0.0895 |

The held-out marginal coverage is close to the nominal 90% target and interval
width grows with horizon. However, complete 16-coordinate endpoint coverage is
only 68.88% and 66.42%; the marginal guarantee must not be described as joint
state coverage.

More importantly, sample half-width has a weak negative association with
realized error. Scaling action displacement by 1.5 changes mean leverage by
only 0.05% at horizon 4 and 0.10% at horizon 8. The current leverage score is
therefore a useful global conformal scale but not evidence that the system can
recognize unfamiliar or unreliable individual predictions.

## Leakage, Refusal, and Reproducibility

Seven invalid cases are rejected: missing actions, transposed/reordered action
horizon, non-finite input, future-state injection, split overlap, calibration
from test episodes, and incompatible model/calibration horizons. Prediction
audits record zero future-observation reads.

The full computation repeats identically locally and in a separate process.
Core SHA-256:
`fba26adda46dc5abddafd0eab8bba340bc2888820a6eacf2c9aa826d089dd516`.
The evidence artifact SHA-256 is
`5a2dfe52931609309e3e30f2ac0f1ae160fce96454882f916f21b9388f66c559`.
Round 23 evidence remains byte-identical.

## Critic and Claim Boundary

The positive result is narrow. Direct models predict endpoints rather than a
physically coherent intermediate trajectory. The overlapping windows are not
independent experimental units. Coordinates have no declared SI meaning. The
dataset contains one simulated task and embodiment with recorded, not planned,
actions. Marginal conformal coverage relies on an exchangeability assumption
and does not establish coverage under real deployment shift.

Passing supports bounded direct multi-horizon structured endpoint prediction
and held-out marginal calibration. It does not support causal identification,
contact mechanics, reliable out-of-distribution detection, autonomous action
generation, real-world transfer, or hardware safety.

## Next Direction

The next reasoning experiment should make uncertainty discriminative rather
than merely globally calibrated. Candidate approaches must be preregistered and
compared fairly: episode-level ensembles, local residual models, learned
heteroscedastic scales, and distance-aware conformal calibration. A valid gate
should use independently constructed covariate/dynamics shifts with ground-truth
targets, not action perturbations whose target future is unknown.

## Artifacts

- `src/multi_horizon_dynamics.py`
- `configs/round24_multi_horizon_uncertainty.json`
- `experiments/24_multi_horizon_uncertainty_harness.py`
- `checkpoints/round-24-multi-horizon-v0_1.json`
- `data/round-24-multi-horizon-uncertainty.json`
- `docs/rounds/24_multi_horizon_uncertainty_plan.md`
