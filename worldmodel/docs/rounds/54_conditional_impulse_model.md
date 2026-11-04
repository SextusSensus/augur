# Round 54: Conditional Normal-Impulse Model

Date: 2026-08-09  
Result: **accepted (10/10 gates passed)**  
Evidence: `data/round-54-conditional-impulse-model.json`

## Accepted model

Round 54 fits normal impulse conditional on a force-bearing contact. The
mechanism-worst selection procedure chose:

- degree-2 causal temporal features;
- `log1p` target transformation;
- ridge `1.0`;
- selection-calibrated Gaussian residual scale and finite-sample 90% conformal
  interval.

Only 91 positive fit rows update weights. Forty-six positive selection rows
choose controls and uncertainty. The 48 calibration and 28 unseen-friction
positive rows remain untouched until their declared audits.

## Results

| Role | Model RMSE | Mean baseline RMSE | Improvement | Model Gaussian NLL | Baseline NLL | 90% coverage | Mean width |
|---|---:|---:|---:|---:|---:|---:|---:|
| Calibration | `0.07609 N*s` | `0.12622 N*s` | 39.71% | `-1.0925` | `-0.6508` | 85.42% | `0.19243 N*s` |
| Unseen friction | `0.07211 N*s` | `0.09396 N*s` | 23.25% | `-1.1738` | `-0.8722` | 85.71% | `0.19541 N*s` |

All predictions and interval bounds are finite, nonnegative, and ordered. Every
transition-index positive slice has finite output. The identity-bound adapter
returns exactly zero impulse when contact is false and the conditional estimate
when contact is true.

## Why this differs from Round 42

Round 42's impulse head regressed 30.1% below the mean baseline on unseen
friction and its interval covered only 69.0%. Round 54 uses the later causal
temporal representation and selects by the worst source-friction stratum rather
than aggregate error. The external result now improves RMSE by 23.25% and
restores coverage above the preregistered 80% floor.

## Accepted claim and boundary

Accepted: **conditional normal-impulse magnitude and uncertainty authority for
force-bearing transitions on the Round 50 task**.

This is not yet a joint unconditional impulse distribution and not yet recursive
history closure. Deployment must combine it with the identity-bound contact
occurrence model, choose a declared probabilistic/decision rule, update history,
and pass a new closed-rollout audit. No planning, policy, hardware, or safety
authority is accepted.

## Identities

- checkpoint core identity:
  `6245bb0a6ed7e24b7a4ff94c93a15943641cd92136b600c1acb8f0af74d8f6bd`;
- checkpoint file SHA-256:
  `57cdf87a2745358b2b7d1a9347f6c3e889b62a5f0532be843b24e1deea1fa10c`;
- core evidence SHA-256:
  `fd304b48426f3ede08452ace647b8446e1736ad883b5648e16767712286ff9a4`;
- evidence file SHA-256:
  `e55b68d90273cc8b3f895a96529c33c2494f3d07014fef5089a2921829fd89af`.

## Next falsifiable step

Create a frozen joint contact-impulse history adapter. Preregister the rule that
turns contact probability and conditional impulse into recursive force/impulse
history, then repeat the five-step rollout with no recorded endogenous history.
