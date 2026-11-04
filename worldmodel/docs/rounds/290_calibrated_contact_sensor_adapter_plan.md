# Round 290 preregistration: calibrated contact sensor adapter

## Purpose

Convert calibrated nonvisual sensor measurements into the structured uncertain
contact detections accepted by Round 289.

## Supported semantic modalities

- tactile activation with calibrated surface point and normal;
- force/torque contact localization with calibrated point and normal;
- proximity/range contact geometry with measured nonnegative gap.

Every measurement carries sensor pose in world coordinates, local point/normal,
body pair, contact hint, timestamp, modality-specific activation, and declared
position/normal/gap standard deviations. The adapter does not implement device
drivers or infer calibration.

## Fusion and refusal

Transform geometry through the supplied sensor extrinsic, reject stale/future or
inactive measurements, group by contact hint and body pair, check pairwise
covariance-normalized consistency, and fuse consistent evidence by inverse
variance. A conflicting group emits no detection and reports the conflict.

## Falsifiers

Biased fusion beyond declared uncertainty, variance inflation over every source,
input-order or world-frame dependence, stale evidence entering a detection,
conflicting modalities emitting a contact, or any execution authority falsifies
acceptance.
