# Round 149: Source On-Policy State-Intervention Acquisition

Date: 2026-08-10  
Decision: accepted, 8/8 gates

## Outcome

Round 149 creates a reproducible training-ready dataset without fitting,
selecting, or calibrating a model. The frozen Round 146 predictor was rolled out
only on Round 145 fit-role source programs. At every model-visited state before
steps 1 through 9, a fresh arbitrary-state PyBullet branch was initialized and
one dimensioned action transition was recorded.

Two independent generations of 87,480 intervention records are byte-identical:

- population SHA-256:
  `3da7b6400e2e34fd27337cc6b80e0abad1ca15c618966b3df11ab744d593b2f6`,
- 9,720 source programs,
- 9,720 interventions at every branch depth 1 through 9,
- 22,785 realized contact transitions,
- maximum predicted object speed `0.884442 m/s`,
- maximum absolute predicted position `1.455 m`.

All initialization requests were acknowledged with zero prebranch physics
steps. Calibration anchors, opened off-grid targets, future reserved mechanisms,
goals, and controllers were not read.

## Reflection finding

All 43,740 positive/negative structural pairs agree within
`1.99e-13`, including predicted state, action, and causal history. Realized
physics is only approximately symmetric: reflection RMSE is `0.004961`, the
maximum absolute realized deviation is `0.311558`, and nine pairs differ in
contact occurrence. These deviations remain labels to learn or calibrate; they
are not projected away.

## Accepted claim and limit

Accepted claim: reproduced source on-policy state-intervention dataset
authority.

This is infrastructure and data evidence only. No new weights exist, and no
claim is made for recursive prediction, planning, control, perception,
hardware, or deployment. A later user-runnable recipe may consume these records
only after its weighting, split, calibration, baselines, and export gates are
frozen.

