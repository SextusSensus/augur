# Round 315: adaptive rotational model-mismatch monitoring

## Result

Withheld: **FAIL, 9/10 preregistered gates**.

The immutable sealed evidence is
`data/round-315-adaptive-rotational-model-mismatch.json`. Round 314 remains
preserved as positive evidence at 10/10.

## What worked

The monitor deterministically selects constant orientation, constant velocity,
or constant acceleration after sufficient evidence. On an unseen piecewise
acceleration trajectory, the `SO(3)` innovation exceeds the normalized threshold
at step 7 (`6737.21`) and enters an explicit `model_mismatch` state. Its reachable
angle inflation grows to `0.5800 rad`, corresponding to a `0.02288 m` rotational
Hausdorff inflation for the declared ellipsoid. Recovery occurs at step 12 only
after the preregistered three-inlier dwell. Replay, frame covariance, occlusion,
retirement, source/evidence hashes, validation, and non-granting authority pass.

## Failed gate and scientific interpretation

The safety contrast fails. The true 90-degree orientation is penetrating
(quadratic `0.330625 < 1`), and the conservative belief abstains, but the nominal
belief also abstains rather than issuing a proposal. More fundamentally, an
innovation monitor cannot detect an arbitrary unobserved jerk before the first
measurement affected by that jerk. Claiming otherwise would violate causality.

The correct pre-observation safety mechanism is a reachable set under a declared
angular-jerk bound. Innovation monitoring remains useful after observation for
model invalidation and recovery, but it cannot replace a disturbance bound.

## Claim boundary

Accepted components are low-order model selection, post-observation mismatch
detection, conservative inflation, and dwell-based recovery for the synthetic
family. Pre-disturbance protection, arbitrary dynamics, calibrated sensor
residuals, hardware safety, runtime activation, and authority remain unproved.

