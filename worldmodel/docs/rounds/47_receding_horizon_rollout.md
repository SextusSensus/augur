# Round 47: Five-Step Receding-Horizon Rollout

Date: 2026-08-09  
Result: **failed (6/10 gates passed)**  
Evidence: `data/round-47-receding-horizon-rollout.json`

## Experiment

Thirty-two new persistent PyBullet sequences used disjoint seeds: 20 source-
friction calibration sequences and 12 unseen-friction sequences. Each performed
five observe-predict-act-observe transitions under the fixed schedule `idle,
chase, fast_chase, lateral_chase, retract`.

The simulator state was re-observed after every action. Models remained frozen;
targets and future telemetry were unavailable during inference. Thus this tests
receding-horizon reuse, not fabricated open-loop prediction.

## Result

Step 0, which matches the one-step training protocol, remained strong. On unseen
friction:

- position RMSE `0.00128 m`, 2.3% of persistence error;
- velocity RMSE `0.04266 m/s`, approximately equal to the best baseline;
- contact Brier score `1.31e-7`.

From step 1 onward, the model left its validated domain. The unseen-friction
aggregate became:

| Quantity | Model | Baseline / quality |
|---|---:|---:|
| Position RMSE | `0.51490 m` | `0.06409 m` persistence |
| Velocity RMSE | `3.49679 m/s` | `0.41372 m/s` best baseline |
| Contact AUROC | `0.6622` | ECE `0.4167` |
| Envelope coverage | 21.7% | required 80% |

Source rollout calibration failed similarly. Four gates failed: calibration
quality, interpolation quality, horizon-wise noninferiority, and envelope
coverage/identity continuity. Identity continuity itself remained exact; the
gate failed because physical-envelope coverage collapsed.

## Failure mechanism

The later observations are structurally different from Round 40's single
post-pulse boundary:

- the velocity reference interval changes from `1/60 s` to `0.1 s`;
- position and velocity move beyond the source feature region;
- cumulative past impulse grows;
- prior actions change robot-object geometry;
- the contact model often saturates at probability `1.0` even after the robot
  and object have separated.

The state heads then extrapolate to multi-metre positions and multi-metre-per-
second velocities. This is distributional extrapolation, not accumulated
open-loop error, because true state was re-observed at every step.

## Decision

No rollout authority is accepted. Round 46 remains authoritative only for its
validated first transition. Later steps must fail closed rather than emit a
valid joint forecast.

## Next falsifiable step

Build a source-only rollout-support contract that detects the step-1-and-later
distribution shift before prediction and invalidates unsupported quantities.
Then collect structured multi-transition training sequences and develop a
time-consistent state representation including current robot-object relative
geometry, recent transition duration, and recent rather than cumulative contact
history. Retraining must follow support containment, not precede it.
