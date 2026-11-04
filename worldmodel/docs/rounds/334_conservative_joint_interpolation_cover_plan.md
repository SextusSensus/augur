# Round 334 preregistration: conservative joint-interpolation cover

Round 333 maps one joint configuration to exact link capsules. Round 334 must
cover the continuum of each capsule under linearly interpolated joint coordinates,
without assuming that a curved revolute trajectory is its endpoint chord.

For temporal cell midpoint `q_m`, spatial capsule station `x_m`, and half joint
increments `delta q_i`, construct a stationary covering sphere centered at
`FK(q_m, x_m)`. Its radius is

`r_capsule + half_spatial_cell + sum_i d_i`,

where prismatic `d_i = |delta q_i|` and revolute
`d_i = 2 R_i sin(min(pi, |delta q_i|)/2)`. Each `R_i` must be a derived,
explicit upper bound on the station's distance from joint axis `i` over the
declared joint-limit box, using home geometry, prismatic limits, and screw-axis
offsets. Telescoping one-joint-at-a-time displacement must justify the sum.

Temporal and spatial cells must cover the closed interpolation interval and full
capsule centerline without gaps. The generated covering spheres become Round 332
grouped bodies and are checked against every obstacle.

The sealed harness must test:

1. dense adversarial revolute, prismatic, mixed, offset-axis, branched, long-link,
   and near-boundary trajectories lie inside the generated analytic cover;
2. a rotation-only collision missed by endpoint chords is rejected by the cover;
3. zero motion reduces to spatial capsule coverage without temporal inflation;
4. refinement never loses continuum coverage and does not reverse an unsafe
   decision to safe for the same physical path;
5. global-frame covariance, reversal of interpolation direction, stable IDs, and
   candidate isolation;
6. exact spatial/temporal cell closure and all cover-body/obstacle work counts;
7. invalid limits, unsupported nonlinear interpolation, non-finite states,
   insufficient cover capacity, unit mismatch, and reach-bound derivation failure
   fail closed without partial bodies or actions;
8. fixed-capacity, allocation-free C ABI integration while v1/v2/v3 remain intact;
9. warning-clean deterministic SDK builds and empirical cover-size/timing scaling;
10. proposal-only, hardware-false, execution-false authority.

Passing may establish a conservative finite cover for declared linear joint-space
interpolations and capsule geometry. It cannot establish arbitrary controller
trajectories, dynamics, torque feasibility, deformable bodies, self-collision,
perception, ROS2/DDS, hard WCET, hardware safety, deployment, or authority.
