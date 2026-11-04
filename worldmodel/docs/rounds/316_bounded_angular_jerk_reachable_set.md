# Round 316: bounded angular-jerk reachable sets

## Result

Accepted: **PASS, 10/10 preregistered gates**.

The sealed artifact is
`data/round-316-bounded-angular-jerk-reachable-set.json`. Round 315 remains
preserved as negative evidence at 9/10.

## Method

Each rotational obstacle belief may declare a nonnegative world-frame angular
jerk norm bound `J_max`. At slice midpoint horizon `t`, the constant-acceleration
orientation remains the nominal center and the additional rotation-vector radius
is `J_max t^3/6`. Velocity and acceleration covariance radii are added using the
declared confidence multiplier. The total angle is converted to a conservative
ellipsoid Hausdorff inflation `2 a_max sin(delta_theta/2)`.

An explicit mismatch without an angular-jerk bound now returns
`abstained_missing_angular_jerk_bound_during_mismatch`. Legacy beliefs without a
mismatch flag preserve legacy behavior; an explicit zero bound exactly reduces
to the legacy Round 314 geometry.

## Evidence

- Positive and negative constant-jerk realizations meet the analytic remainder.
- Reachable angles increase monotonically with horizon and jerk bound.
- Monotonic fixture angles: `0.0017166`, `0.0137329`, `0.0274658 rad`.
- Nominal constant acceleration proposes an action.
- The bounded-jerk reachable set abstains before observation.
- An admissible realized angle is `1.58333 rad`; its nominal ellipsoid quadratic
  is `0.252475 < 1`, confirming penetration of nominal geometry.
- Invalid bounds are rejected; replay, frame covariance, finite work,
  occlusion/retirement, hashes, and non-granting authority pass.

## Claim boundary

This establishes a causal finite-horizon safety enclosure under a declared finite
angular-jerk norm bound. It does not establish that the bound is calibrated for
real hardware, cover unbounded disturbances, solve partial-view perception, or
grant runtime/hardware authority.

