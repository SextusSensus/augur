# Round 34: Velocity-Identification Substrate

Date: 2026-08-09  
Result: **passed (10/10 gates)**  
Evidence: `data/round-34-velocity-substrate.json`

## Accepted result

Round 34 establishes a mechanism-balanced PyBullet substrate suitable for
learned velocity-model research. It contains 210 deterministic episodes with
nonzero velocity at every forecast boundary:

- source fit: 100 episodes;
- source selection: 40 episodes;
- source calibration: 40 episodes;
- unseen-friction interpolation test: 30 episodes.

Every source split contains equal counts at friction `0.10`, `0.30`, `0.55`,
`0.80`, and `1.10`. All 210 seeds are unique.

## Identification evidence

Median forecast-boundary speed was approximately `1.09 m/s`, and 100% of every
split exceeded `0.01 m/s`. Median estimated deceleration increased monotonically
with friction:

| Friction | Median estimated deceleration |
|---:|---:|
| 0.10 | `1.061 m/s²` |
| 0.30 | `2.865 m/s²` |
| 0.55 | `6.321 m/s²` |
| 0.80 | `10.416 m/s²` |
| 1.10 | `12.753 m/s²` |

Fit-derived four-dimensional support coverage was 100% for selection,
calibration, and unseen-friction interpolation.

## Physics baseline

A context-only finite-difference acceleration estimate predicted velocity after
the `0.1 s` coast. It used only velocity before and after a `1/60 s` diagnostic
coast and the forecast duration.

| Split | Persistence RMSE | Physics RMSE | Improvement |
|---|---:|---:|---:|
| Calibration | `0.417999 m/s` | `0.096418 m/s` | 76.9% |
| Interpolation | `0.459364 m/s` | `0.043625 m/s` | 90.5% |

Targets, mechanism descriptors, regime labels, and future contact were excluded
from prediction. Energy remained below `0.173 J`.

## Scientific interpretation

Round 33 failed partly because forecast boundaries were nearly stationary and
source splits were poorly conditioned. Round 34 demonstrates that deliberate
excitation, balanced mechanisms, and a dimensionally grounded context baseline
produce a learnable and auditable velocity problem.

The next round may train a learned residual correction on top of the physics
baseline. It must beat the already-strong physics baseline, not merely
persistence, and independently earn validity.

## Claim boundary

Accepted: **a velocity-identifying balanced simulation substrate suitable for
learned-model research**.

Not accepted: a learned velocity model, general physical causality, action or
policy authority, hardware behavior, safety, or cross-robot generalization.
