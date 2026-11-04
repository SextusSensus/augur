# Round 51: Time-Consistent Temporal Transition Model

Date: 2026-08-09  
Result: **accepted (10/10 gates passed)**  
Evidence: `data/round-51-temporal-transition-model.json`

## Accepted models

Round 51 trains the first model on the Round 50 time-consistent state:

- a joint next-position/next-velocity residual head;
- an independent probabilistic force-contact head;
- no impulse-magnitude head.

Both selected degree-2 feature maps with ridge `1.0`. The state residual blend is
`0.75`; the contact temperature is `0.75`. All weights use fit only, controls use
selection, and authority comes only from untouched source calibration.

## State results

| Split | Position RMSE | Best position baseline | Velocity RMSE | Velocity persistence |
|---|---:|---:|---:|---:|
| Calibration | `0.01031 m` | `0.02299 m` | `0.18848 m/s` | `0.38346 m/s` |
| Unseen friction | `0.01088 m` | `0.02222 m` | `0.19162 m/s` | `0.36813 m/s` |

Calibration grants independent position and velocity authority. On unseen
friction, position improves 51.0% over constant-velocity kinematics and velocity
improves 47.9% over persistence.

## Contact results

| Split | AUROC | Brier score | Brier improvement | ECE |
|---|---:|---:|---:|---:|
| Calibration | `0.9989` | `0.01615` | 93.2% | `0.0289` |
| Unseen friction | `0.9962` | `0.02422` | 89.7% | `0.0434` |

Contact occurrence independently earns authority. Predictions remain finite at
all five transition indices and both target classes occur in the external role.

## Identities

- state checkpoint:
  `ccbd3d51236bb78f3c9db114aed6354fe3083b25f9e29701e39006c7a5890973`;
- contact checkpoint:
  `34c8f4e291f7886ebd23edeb0743162249bfa73d350c8b07d01804d825f8a5b2`.

## Scientific meaning

The explicit temporal state repairs the representation failure from Round 47:
one model now predicts transitions across all five sequence indices rather than
extrapolating a single post-pulse boundary. The strong external result is
evidence for one-transition Markov usefulness, but not yet proof that recursive
predictions remain coherent.

## Claim boundary

Accepted: **quantity-specific one-transition temporal position, velocity, and
force-contact occurrence authority on the Round 50 task**.

Not accepted: teacher-forced sequence consistency, open-loop rollout, impulse
magnitude, planning, policy, hardware, or safety.

## Next falsifiable step

Evaluate the frozen model across complete true-state sequences, stratified by
transition index and action history. Require stable per-index accuracy,
calibration, identities, and joint validity before attempting any predicted-state
rollout.
