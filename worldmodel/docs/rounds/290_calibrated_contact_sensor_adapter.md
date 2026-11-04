# Round 290: calibrated nonvisual contact sensor adapter

## Result

**PASS — 10/10 sealed gates. Calibrated semantic sensor fusion accepted.**

The adapter transforms calibrated tactile, force/torque-contact, and proximity
geometry from sensor frames into world coordinates, enforces time/activation
rules, checks cross-modal consistency, and inverse-variance fuses evidence into
the Round 289 structured detection schema.

## Evidence

- Three modalities fuse in `100/100` frames.
- Maximum fused position standard deviation: `0.00461`, below every source's
  minimum `0.006` standard deviation.
- Declared three-sigma position coverage: 100%.
- Normal norm error: `2.22e-16`.
- Measurement-order error: zero; world-frame error: `4.44e-16`.
- Stale and inactive measurements are excluded with explicit reasons.
- A cross-modal geometric conflict reports `partial_sensor_conflict` and emits
  no detection.
- Fusion provenance retains all contributing sensor identities and modalities.

## Boundary

Inputs are already calibrated semantic measurements. Device drivers, extrinsic
calibration estimation, raw taxel/depth/image processing, clock synchronization,
real-noise validation, and hardware authority remain external.
