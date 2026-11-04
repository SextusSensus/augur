# Round 51 Time-Consistent Temporal Transition Model Plan

Date preregistered: 2026-08-09  
Status: **preregistered before model-result inspection**

## Question

Can the Round 50 candidate temporal state predict next object position, next
object velocity, and force-bearing contact across transition indices and unseen
friction without descriptor or future-result leakage?

## Data roles

Use the exact Round 50 dataset. Fit weights on `fit`; select degree, ridge, blend,
and contact temperature on `selection`; grant quantity-specific authority only
on untouched `calibration`; audit `interpolation_test` once. Sequences and paired
groups remain intact within their declared roles.

## State model

Use the exact 22 inputs. Candidate deterministic feature maps are degree 1 and
degree 2 (squares and pairwise products in declared order), standardized from fit
only. Ridge candidates are `[1e-4,1e-2,1,100]`; residual blends are
`[0.25,0.5,0.75,1]`.

Predict four residuals jointly:

- next position relative to constant-velocity kinematics
  `x_t + v_t * 0.1 s`;
- next velocity relative to persistence `v_t`.

Select the candidate minimizing the worse of its selection position ratio to
the better of position persistence/kinematics and its velocity ratio to
velocity persistence; break ties by mean ratio, smaller degree/blend, then
larger ridge.

## Contact model

Use a separate ridge-logistic head with degrees `[1,2]`, ridges
`[1e-4,1e-2,1,100]`, and temperatures `[0.5,0.75,1,1.5,2]`. Select by selection
Brier score, then log loss, smaller degree, and larger ridge. No impulse target
enters either model.

## Frozen gates

1. exact Round 50 dataset/evidence lineage and unchanged role identities;
2. exact causal 22-feature input and deterministic declared feature maps;
3. exact state/contact candidate enumeration and selection objectives;
4. final checkpoints fit source-fit weights only with selected controls;
5. calibration position improves >= 20% over its best baseline and velocity
   improves >= 10% over persistence, granting separate state authorities;
6. calibration contact AUROC >= 0.90, Brier improves >= 20% over fit prevalence,
   and ECE <= 0.15, granting separate occurrence authority;
7. unseen position/velocity meet the same improvement thresholds;
8. unseen contact meets the same AUROC/Brier/ECE thresholds and every transition
   index has finite predictions with both target classes across the full role;
9. malformed checkpoints, wrong feature order/dimension, target/friction/future
   injection, nonfinite state, invalid probability/temperature, changed
   identities, and impulse-head/output attempts are refused;
10. checkpoints, traces, predictions, metrics, refusals, and core evidence
    reproduce byte-identically in another process while Round 50 remains
    unchanged.

## Claim boundary

Passing grants one-transition temporal authority for each quantity that passes.
It does not establish teacher-forced sequence consistency, open-loop rollout,
planning, policy, hardware, or safety. Impulse magnitude remains excluded.

## Planned artifacts

- `src/temporal_transition_model.py`;
- `configs/round51_temporal_transition_model.json`;
- `checkpoints/round-51-temporal-transition-v0_1.json`;
- `experiments/51_temporal_transition_model_harness.py`;
- `data/round-51-temporal-transition-model.json`;
- `docs/rounds/51_temporal_transition_model.md`.
