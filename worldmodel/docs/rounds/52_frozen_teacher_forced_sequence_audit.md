# Round 52: Frozen Teacher-Forced Sequence Audit

Date: 2026-08-09  
Result: **accepted (10/10 gates passed)**  
Evidence: `data/round-52-teacher-forced-sequence-audit.json`

## What was tested

The Round 51 checkpoint was loaded without retraining or parameter updates and
evaluated in complete Round 50 sequences. At every transition, the model
received the true observed causal state. The audit covered 25 calibration
sequences (125 transitions) and 15 unseen-friction sequences (75 transitions).

Results were partitioned by transition index, current action, previous action,
and complete action-prefix history. No predicted state was fed into a later
transition.

## Full-role results

| Role | Position RMSE | Position improvement | Velocity RMSE | Velocity improvement | Contact AUROC | Contact Brier | ECE | Joint state success |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Calibration | `0.01031 m` | 55.13% | `0.18848 m/s` | 50.85% | `0.9989` | `0.01615` | `0.02890` | 96.0% |
| Unseen friction | `0.01088 m` | 51.03% | `0.19162 m/s` | 47.95% | `0.9962` | `0.02422` | `0.04342` | 97.33% |

Joint success requires position error <= `0.04 m` and velocity error <=
`0.75 m/s` on the same transition.

## Stability across transition depth

| Role | Index | Position improvement | Velocity improvement | Contact AUROC | Joint success |
|---|---:|---:|---:|---:|---:|
| Calibration | 0 | 63.44% | 62.65% | `1.0` | 100% |
| Calibration | 1 | 59.36% | 49.00% | `1.0` | 100% |
| Calibration | 2 | 60.15% | 54.28% | `1.0` | 92% |
| Calibration | 3 | 50.67% | 49.04% | `1.0` | 96% |
| Calibration | 4 | 49.29% | 45.56% | `1.0` | 92% |
| Unseen friction | 0 | 59.60% | 55.14% | `1.0` | 100% |
| Unseen friction | 1 | 53.68% | 48.71% | `1.0` | 100% |
| Unseen friction | 2 | 42.89% | 39.63% | `1.0` | 100% |
| Unseen friction | 3 | 61.25% | 55.04% | `1.0` | 93.33% |
| Unseen friction | 4 | 36.61% | 34.68% | `1.0` | 93.33% |

Every eligible current-action and previous-action slice beat both state
baselines. All action-prefix slices were finite, bounded, and retained exact
coverage. The checkpoint and all upstream evidence remained byte-unchanged.

## Scientific meaning

The model's advantage was not produced by averaging one strong transition depth
over weak later depths. With observed state restored at each step, the same
frozen model remains useful throughout the five-step process and under unseen
friction. This is not evidence that model-generated states remain
on-distribution: teacher forcing intentionally removes recursive error
accumulation.

## Accepted claim and boundary

Accepted: **frozen teacher-forced sequence consistency for the Round 51
position, velocity, and force-contact occurrence authorities on this task**.

Not accepted: recursive/open-loop rollout, long-horizon prediction, impulse
magnitude, planning, policy, hardware transfer, or safety.

## Reproducibility

- core evidence SHA-256:
  `a2a3332002230a79a68cbc1db98fc71eb0fb883021d513b7058bca7cc9287f21`;
- evidence file SHA-256:
  `38ce9c06ccf11535bee32baf34ea024ff35755ed9afe8e32aad0ae863a12c6c0`;
- child-process reproduction matched exactly;
- nine malformed/leaking/recursive cases were refused.

## Next falsifiable step

Preregister a predicted-state rollout experiment. Replace only the object
position and velocity fields with prior predictions, preserve exogenous
robot/action/context observations, measure error growth at every horizon, and
compare against persistence and analytic baselines. Do not grant rollout or
planning authority unless recursive validity passes independently.
