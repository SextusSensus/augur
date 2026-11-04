# Round 42: Probabilistic Force-Bearing Contact and Impulse

Date: 2026-08-09  
Result: **failed (8/10 gates passed)**  
Evidence: `data/round-42-probabilistic-contact.json`

## Experiment

Round 42 trained two linked models on the accepted Round 41 target:

1. ridge-logistic force-bearing occurrence probability with held-group
   temperature calibration;
2. positive-case log-impulse ridge regression with a 90% log-conformal interval.

Source calibration was divided by complete five-action groups into disjoint
calibrator and authority halves. Unseen-friction interpolation remained
untouched.

## Occurrence probability result

| Metric | Authority audit | Interpolation |
|---|---:|---:|
| AUROC | `1.0000` | `0.9933` |
| Brier score | `0.00874` | `0.02805` |
| Brier improvement vs prevalence | 96.5% | 88.8% |
| ECE, five bins | `0.0363` | `0.0378` |

The occurrence component passed every frozen probability-quality gate and
transferred strongly to unseen friction.

## Conditional impulse failure

Authority impulse prediction was useful:

- model RMSE: `0.05458 N·s`;
- fit-positive mean baseline RMSE: `0.09466 N·s`;
- improvement: 42.3%;
- conformal coverage: 88.5%.

Interpolation did not transfer:

- model RMSE: `0.09035 N·s`;
- mean baseline RMSE: `0.06946 N·s`;
- regression: 30.1%;
- nominal 90% interval coverage: 69.0%.

Both impulse noninferiority and external interval-coverage gates failed.

## Scientific interpretation

Occurrence is governed strongly by observable relative motion and future
action. Impulse magnitude is more mechanism-sensitive: a model can know that
force transfer will occur without knowing its magnitude across unseen friction.
The two outputs require separate authority.

The next round should promote the frozen occurrence model alone under a
probabilistic contact contract. Impulse must remain invalid until a more
mechanism-robust physical or hybrid model earns transfer and interval coverage.

## Claim boundary

No combined occurrence-plus-impulse claim is accepted. The occurrence model has
strong component evidence but has not yet passed an independently preregistered
authority contract. Impulse magnitude and uncertainty remain invalid.
