# Round 42 Probabilistic Force-Bearing Contact Model Plan

Date preregistered: 2026-08-09  
Status: **preregistered before implementation or model-result inspection**

## Question

Can structured pre-forecast state and future action predict force-bearing contact
probability and conditional impulse with calibrated uncertainty across unseen
friction?

## Data roles

Regenerate the exact Round 40 trajectories and use the exact Round 41 target
artifact. Train weights on source fit and select hyperparameters on source
selection. Split source calibration by complete sorted paired groups: even-index
groups calibrate probability and impulse intervals; odd-index groups are an
untouched source authority audit. No five-action matched group crosses the split.
Interpolation remains untouched.

## Models

Use the exact ten scalar values from the declared Round 41 input. Standardize on
source fit only.

- Occurrence: ridge logistic regression with candidates
  `[1e-4, 1e-2, 1, 100]`, selected by source-selection Brier score, then log
  loss, then larger ridge.
- Probability calibration: temperature candidates
  `[0.5, 0.75, 1, 1.5, 2]`, selected on calibration-calibrator Brier score.
- Conditional impulse: ridge regression of `log(impulse)` on force-bearing fit
  cases, same ridge candidates, selected by positive selection log-RMSE.
- Uncertainty: symmetric absolute log-residual radius at the 90th finite-sample
  quantile (`method="higher"`) from positive calibration-calibrator cases.
  Exponentiated bounds must be positive and ordered.

## Frozen gates

1. exact Round 40/41 dataset, target, evidence, and split lineage;
2. complete matched groups stay within roles and calibration halves, with no
   seed or episode overlap;
3. occurrence and impulse candidates exactly minimize their frozen selection
   objectives; temperature exactly minimizes calibrator Brier score;
4. authority-audit AUROC is at least 0.90, Brier improves at least 30% over the
   fit-prevalence constant, and ECE with five equal-width bins is at most 0.15;
5. interpolation AUROC is at least 0.90, Brier improves at least 20% over the
   fit-prevalence constant, and ECE is at most 0.15;
6. authority positive-case impulse RMSE improves at least 20% over the fit-
   positive mean baseline;
7. interpolation positive-case impulse RMSE is no worse than the fit-positive
   mean baseline;
8. 90% log-conformal impulse intervals cover at least 80% of positive authority
   and interpolation cases, with finite positive ordered bounds;
9. malformed checkpoints/calibration artifacts, target/friction/descriptor/
   future-result injection, missing commands, nonfinite input, invalid
   probability/intervals, and changed identities are refused;
10. checkpoints, selection/calibration traces, predictions, metrics, refusals,
    and evidence reproduce byte-identically in another process while prior
    evidence remains unchanged.

## Claim boundary

Passing supports probabilistic force-bearing occurrence and conditional impulse
forecasting with calibrated intervals on the Round 40 short-horizon friction
task. It does not yet integrate contact into the Round 39 state contract or
support action policies, hardware, or safety.

## Planned artifacts

- `src/contact_model.py`;
- `configs/round42_probabilistic_contact.json`;
- `checkpoints/round-42-probabilistic-contact-v0_1.json`;
- `experiments/42_probabilistic_contact_harness.py`;
- `data/round-42-probabilistic-contact.json`;
- `docs/rounds/42_probabilistic_contact.md`.
