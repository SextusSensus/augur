# Round 243: Pose-Derived Contact Jacobians

Result: **PASS**, 10/10 gates.

Contact Jacobians are no longer oracle intervals for planar serial robots. For each
link endpoint, cumulative joint-angle intervals are formed by addition. Exact
scalar sine/cosine ranges check interval endpoints and every enclosed critical
point. Interval length/trigonometric products then enclose

`dx_p/dq_k = -sum_{r=k..p} l_r sin(theta_r)`,
`dy_p/dq_k =  sum_{r=k..p} l_r cos(theta_r)`.

Multiple contact endpoints produce interleaved world-frame `(x,y)` rows. The
derived Jacobian, full SPD inertia interval, compliance, demand, and friction then
compose through the effective-operator and contact-reachability certificates.

All 90 pose-derived boxes through three contacts certify, including 46 slip-mode
boxes. Every one of 20,480 exhaustive joint/geometry/full-physics corners and
20,070 sampled serial-chain mechanisms has its direct Jacobian and nonlinear
contact impulse contained. Every sampled mode remains consistent.

Point Jacobian error, full-period trigonometric-extremum error, planar mirror error,
and contact-permutation error are all exactly zero. Widening pose/geometry never
narrows a Jacobian interval. Duplicate contact links raise validation errors; a
wide `[-pi,pi]` pose box returns `abstained_pose_derived_reachability` with no
impulse. Provenance/replay are deterministic and all outputs nongranting.

This supports planar revolute serial chains and point contacts at link endpoints.
It does not certify 3D spatial, branched, closed-chain, or prismatic kinematics;
uncertain contact frames; mode crossings; real-time operation; hardware safety;
or execution authority.
