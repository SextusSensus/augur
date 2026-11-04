# Round 334: conservative joint-interpolation cover

## Result

Accepted: **PASS, 10/10 preregistered gates**.

The sealed artifact is
`data/round-334-conservative-joint-interpolation-cover.json`.

## Mathematical and native result

ABI v4 generates a nested hierarchy of stationary covering spheres for capsules
under linearly interpolated joint coordinates. Every cell is centered at midpoint
forward kinematics and inflated by capsule radius, half its spatial-cell length,
and a telescoping sum of analytic prismatic/revolute displacement bounds. Level
`L+1` retains every sphere from levels `0..L`, so refinement cannot erase a prior
unsafe witness.

Dense revolute, prismatic, mixed, branched, long-link, reversal, and boundary
samples lie inside the finest declared cells. Minimum observed slack is
`-5.55e-17 m`, numerical zero under the `2e-12 m` containment tolerance. A link
rotating through a half-circle intersects an obstacle at the arc apex while its
endpoint chord lies on the x-axis and misses; the cover detects the collision.
Zero joint motion produces exactly zero temporal inflation.

Two-link nested counts are `2 / 10 / 42 / 170` spheres at levels `0..3`. The
five-link level-3 hierarchy contains `425` spheres and generates in `615.25 us`
sampled median and `918.214 us` p99. Frame covariance error is `4.44e-16`.
Seven nonlinear, non-finite, unit, limit, capacity, null, and alias cases fail
without partial output. ABI v1/v2/v3 behavior remains intact.

## Claim boundary

This establishes a conservative finite cover for declared linear joint-space
interpolation. It does not yet certify all cover spheres against obstacles in one
native transaction, nor establish arbitrary controller trajectories, dynamics,
self-collision, ROS2/DDS, WCET, hardware safety, deployment, or authority.
