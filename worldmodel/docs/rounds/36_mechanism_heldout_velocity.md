# Round 36: Mechanism-Held-Out Velocity Selection

Date: 2026-08-09  
Result: **failed (6/10 gates passed)**  
Evidence: `data/round-36-mechanism-heldout-velocity.json`

## Experiment

Round 36 selected residual hyperparameters by leave-one-source-friction-out
cross-validation. Every one of 35 ridge/blend candidates was trained and scored
across five disjoint mechanism folds. Selection minimized the worst fold ratio
of hybrid RMSE to physics RMSE.

The winner was ridge `100` and residual blend `0.10`. A final model using those
controls was fit once on all source-fit episodes.

## Result

Mechanism-held-out selection corrected Round 35's external regression:

- interpolation hybrid RMSE: `0.041482 m/s`;
- interpolation physics RMSE: `0.043625 m/s`;
- interpolation persistence RMSE: `0.459364 m/s`.

The hybrid is 4.9% better than physics and 91.0% better than persistence on the
external interpolation split. However, source calibration improved by only
5.3%:

- calibration hybrid: `0.091275 m/s`;
- calibration physics: `0.096418 m/s`.

That is below the frozen 10% authority margin. Authority was denied before
external inspection, making valid coverage zero by design.

## Interpretation

Worst-mechanism selection traded source fit for transfer robustness exactly as
intended, but a single global residual strength cannot simultaneously deliver a
large aggregate source gain and robust behavior across all friction mechanisms.
The low-friction fold is especially unforgiving because the physics baseline is
already extremely accurate there, so even small corrections have a large error
ratio.

The next hypothesis should be conditional partial authority using only
observable pre-forecast dynamics. Residual corrections may be authorized in
deceleration regions where source calibration demonstrates a meaningful gain,
while physics remains the explicit, valid baseline elsewhere. This must be
predeclared by source-only bins and must not use friction labels at inference.

## Claim boundary

No learned velocity authority is accepted. Round 34's context-only physics
baseline remains the velocity reference. Round 32's position contract remains
accepted. No action, hardware, safety, or cross-robot claim is supported.
