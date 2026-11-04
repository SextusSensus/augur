# Round 288 preregistration: uncertainty-aware contact tracking

## Goal

Infer persistent contact identities and filtered structured geometry from noisy
contact detections without using images, video generation, or appearance.

## Observation model

Each detection declares body pair, world point, world normal, gap estimate, and
standard deviations for position, normal angle, and gap. Geometry is represented
in body-A local coordinates so association follows body motion and remains
equivariant under world-frame changes.

## Association and refusal

Use covariance-normalized point, normal-angle, and gap innovation with global
one-to-one assignment. Enforce body-pair compatibility and a fixed statistical
gate. If two existing tracks are near-equal candidates for a detection, mark it
ambiguous and emit no physical contact for that detection. Tracks survive a
bounded missed-observation window and may reacquire their identity; births and
deaths are explicit.

Filtered outputs use a conservative lower confidence bound for nonnegative gap
and carry their remaining uncertainties. They are structured observations, not
execution authority.

## Falsifiers

Identity swaps under declared noise, order dependence, world-frame dependence,
failure to reacquire after bounded occlusion, overconfident covariance, or any
ambiguous detection emitted as a usable physical contact falsifies acceptance.
