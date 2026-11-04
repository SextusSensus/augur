# Round 243 Plan: Pose-Derived Contact Jacobians

For a planar serial chain, cumulative link angle is
`theta_r=sum_{k<=r} q_k`. The endpoint of link `p` has Jacobian

`dx_p/dq_k = -sum_{r=k..p} l_r sin(theta_r)`,
`dy_p/dq_k =  sum_{r=k..p} l_r cos(theta_r)` for `k<=p`, and zero otherwise.

Given joint-angle and positive link-length intervals, bound every cumulative angle
by interval addition. Compute exact scalar sine/cosine ranges by checking endpoints
and all enclosed critical points, then use interval products and sums to enclose
every Jacobian component. Multiple declared link endpoints produce interleaved
`(x,y)` contact-coordinate rows. Record joint, geometry, contact-link, coordinate,
and dependency metadata.

Compose the derived Jacobian with Round 242 full-inertia reachability. Require
point equality; at least 20,000 exhaustive pose/geometry/full-physics corners;
more than 20,000 sampled serial-chain mechanisms; Jacobian/operator/impulse
containment and mode consistency; trigonometric-extremum coverage; width
monotonicity; planar mirror and contact permutation equivariance; malformed versus
unsupported taxonomy; deterministic provenance; and nongranting output.

This supports planar revolute serial chains and point contacts at link endpoints.
It does not cover 3D spatial Jacobians, prismatic/branched/closed chains, uncertain
contact frames, mode transitions, real-time operation, or hardware execution.
