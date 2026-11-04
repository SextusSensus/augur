# Round 314: corrected angular-acceleration reacquisition and sweep

## Result

Accepted: **PASS, 10/10 preregistered gates**.

The sealed evidence is
`data/round-314-corrected-angular-acceleration.json`. Round 313 remains preserved
as negative evidence at 8/10; this round does not rewrite that historical result.

## What changed

Acceleration states now carry an `observed_velocity_streak`. Occlusion resets the
streak. The first returned velocity seeds a new finite-difference baseline,
reports `insufficient_acceleration_reacquisition_history`, and retains or grows
acceleration covariance. Only a second consecutive returned velocity estimates
acceleration and contracts its covariance.

The collision fixture now follows one consistent quadratic angular trajectory:
endpoint angular velocity `80 rad/s`, angular acceleration `14000 rad/s^2`, and
prediction interval `0.01 s`. The constant-velocity projection rotates `0.8 rad`
and permits a proposal; the acceleration-aware projection rotates about `1.5 rad`
and abstains because no jointly safe action remains.

## Measurements

- Ordinary acceleration error: `1.998e-11 rad/s^2`.
- Ordinary endpoint angular-velocity error: `2.994e-5 rad/s`.
- Fast acceleration estimate: `13995.8433 rad/s^2`.
- Fast acceleration error: `4.1567 rad/s^2`, below the preregistered `300` bound.
- First post-occlusion status: `insufficient_acceleration_reacquisition_history`.
- Constant-velocity collision status: `certified_rotating_ellipsoid_feedback_proposal`.
- Acceleration-aware status: `abstained_no_joint_clf_rotating_ellipsoid_action`.

## Accepted claim boundary

For the declared fully observed, ordered-triaxial, constant-angular-acceleration
setting, three orientations identify acceleration, two consecutive velocity
observations are required after occlusion, and the resulting belief can make a
more conservative rotating-ellipsoid safety decision than constant velocity.

This does not establish angular jerk, arbitrary rotational dynamics, partial
views, deforming objects, hardware safety, runtime activation, or execution
authority.

