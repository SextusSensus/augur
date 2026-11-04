# Round 54 Conditional Impulse Model Plan

Date preregistered: 2026-08-09  
Status: **preregistered before candidate-result inspection**

## Question

Can the causal Round 50 temporal state support a source-trained conditional
normal-impulse distribution that improves on a source mean, transfers without
regression to unseen friction, and provides calibrated uncertainty?

## Target and factorization

The output is normal impulse `J >= 0` in `N*s`, conditional on the ground-truth
force-bearing event `C=1` for independent component evaluation:

`p(C, J | state, action) = p(C | state, action) p(J | C=1, state, action)`.

Round 51 already authorizes the first factor. Round 54 evaluates only the
second. No negative-contact row may enter conditional fitting or scoring, and
no target, friction label, future result, or simulator trace is available at
inference.

## Data roles

- fit weights and feature normalization on positive `fit` rows only;
- select representation/ridge by positive `selection` rows only;
- calibrate residual scale and conformal radius from selection only;
- grant source authority on untouched positive `calibration` rows;
- inspect positive `interpolation_test` once for unseen-friction transfer;
- keep complete sequence identities in their existing Round 50 roles.

## Frozen candidates

Use the exact causal 22 features with deterministic degree-1 and degree-2 maps.
Fit ridge regression candidates for raw impulse and `log1p(impulse)` with ridge
values `[0.01, 1, 100, 10000]`. Predictions are inverse-transformed when needed
and constrained nonnegative by the declared output link.

Select by the worst normalized RMSE across selection friction strata relative
to the fit-positive mean, then overall normalized RMSE, smaller degree, raw
before log on ties, and larger ridge. This mechanism-worst selection replaces
the aggregate selection that failed to transfer in Round 42.

Use selection residuals to freeze:

- a Gaussian residual scale for conditional negative log likelihood;
- a finite-sample 90% absolute-residual conformal radius.

The baseline distribution uses the fit-positive mean, fit-positive residual
scale, and its selection-calibrated conformal radius.

## Frozen gates

1. exact Round 50 lineage, roles, positive counts, units, and force/impulse
   equivalence (`C=1 iff J>0`);
2. exact causal feature maps, candidate enumeration, mechanism-worst selection,
   and positive-only fitting/scoring;
3. selected weights use fit only and uncertainty calibration uses selection only;
4. source calibration RMSE improves >=20% over the fit-positive mean and
   Gaussian NLL improves over the baseline distribution;
5. source 90% interval coverage is in `[0.80,1.00]`, mean width is finite, and
   every conditional prediction/interval is nonnegative and ordered;
6. unseen-friction RMSE is no worse than the fit-positive mean and Gaussian NLL
   is no worse than baseline;
7. unseen 90% interval coverage is in `[0.80,1.00]` with finite width and every
   transition-index positive slice is finite;
8. an identity-bound joint adapter emits exactly zero impulse when contact is
   false and the conditional nonnegative estimate when contact is true;
9. negative-contact fitting/scoring, target/friction/future/trace injection,
   wrong features/units, nonfinite input, invalid interval, checkpoint mutation,
   and unsigned integration are refused;
10. checkpoint, predictions, metrics, selection trace, refusals, and core
    evidence reproduce byte-identically in another process while all upstream
    artifacts remain unchanged.

## Claim boundary

Passing grants conditional normal-impulse magnitude and interval authority on
this task. It does not yet grant recursively generated impulse history: that
requires integration with predicted contact, explicit history recurrence, and a
new closed-rollout audit. It grants no planning, policy, hardware, or safety
authority.

## Planned artifacts

- `src/conditional_impulse_model.py`;
- `configs/round54_conditional_impulse_model.json`;
- `checkpoints/round-54-conditional-impulse-v0_1.json`;
- `experiments/54_conditional_impulse_model_harness.py`;
- `data/round-54-conditional-impulse-model.json`;
- `docs/rounds/54_conditional_impulse_model.md`.
