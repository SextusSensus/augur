# Round 316 preregistration: bounded angular-jerk reachable sets

Round 315 shows that innovation cannot anticipate an arbitrary unobserved jerk.
Add a declared angular-jerk disturbance bound to the rotational belief and use it
to enclose future orientation before the next observation.

For horizon `t`, constant-acceleration orientation is the nominal center and the
unmodeled rotation-vector remainder is bounded by

`delta_theta(t) <= J_max t^3 / 6`,

where `J_max` is a nonnegative world-frame angular-jerk norm bound. Combine this
remainder with angular-velocity and angular-acceleration covariance bounds without
assuming independence beyond the declared covariance model. Convert the total
angle bound to ellipsoid Hausdorff inflation

`delta_shape <= 2 a_max sin(min(pi, delta_theta) / 2)`.

The sealed harness must test:

1. exact zero-jerk reduction to Round 314 behavior;
2. analytic enclosure of constant positive and negative jerk trajectories;
3. monotonicity in jerk bound and prediction horizon;
4. a pre-observation fixture where nominal constant acceleration proposes an
   action, the bounded-jerk set abstains, and the admissible realized trajectory
   penetrates the nominal geometry;
5. rejection of negative/nonfinite bounds and explicit abstention when no bound
   is available while the monitor is mismatched;
6. replay, global-frame covariance, finite work, immutable prior evidence,
   occlusion/retirement semantics, and non-granting authority.

Passing may establish safety enclosure for a declared finite angular-jerk bound.
It cannot establish that the bound is correct for real hardware, arbitrary
unbounded disturbances, partial-view perception, hardware safety, or authority.
