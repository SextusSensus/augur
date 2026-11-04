# Round 320: orientation-noise bound calibration

## Result

Accepted: **PASS, 10/10 preregistered gates**.

The sealed artifact is
`data/round-320-orientation-noise-bound-calibration.json`.

## Method and evidence

Paired reference and observed orientations produce geodesic residuals
`||Log(R_observed R_reference^T)||`. Residuals are rounded upward into integer
microradian quanta and calibrated separately by sensor device, orientation
estimator version, and motion regime. A group cannot mix reference provenance.

- Analytic residual: `0.0012300000000000097 rad`, with sign symmetry and global-
  frame invariance passing.
- Arm rank/bound: `45 / 540 microrad`, dispatched as `0.00054 rad`.
- Held-out coverage: `0.92` for `cam_a/pose_v1/fast` and `0.91` for
  `imu_b/fusion_v2/smooth`, with exact binomial intervals recorded.
- Provenance is respectively `synthetic_truth` and `motion_capture`.
- Unknown groups abstain; calibration/evaluation overlap and mixed provenance are
  rejected.
- The calibrated bound reaches Round 319 unchanged, producing jerk upper score
  `8.13773 rad/s^3` in the declared fixture.

## Claim boundary

This establishes groupwise marginal error calibration against the explicitly
declared references. It does not prove those references are truth, deployment
exchangeability, partial-view validity, hardware safety, or authority.

