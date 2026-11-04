# Round 307 preregistration: oriented-ellipsoid swept-volume safety

## Geometry

Represent each obstacle by center/velocity belief, orientation `R`, positive
semi-axes `a`, and uncertainty. Inflate every semi-axis by robot bounding-sphere
radius, safety margin, center/velocity uncertainty, and axis uncertainty. This
axis-wise ellipsoid conservatively contains the Minkowski sum with the robot
sphere.

For the relative segment `r(tau)=r0+tau(r1-r0)`, compute the exact minimum of

`phi(tau)=r(tau)^T R diag((a+inflation)^-2) R^T r(tau)`

over `tau in [0,1]`. A physical scenario is safe only when `min phi >= 1`.

## Acceptance gates

1. Reject malformed IDs, orientations, semi-axes, covariance, uncertainty,
   body references, margins, and duplicate obstacles.
2. Match analytic interior and endpoint minima for oriented ellipsoids.
3. Demonstrate a collision occurring between safe endpoints.
4. Demonstrate a long-thin obstacle where the ellipsoid admits a safe action
   rejected by its circumscribed-sphere approximation.
5. Demonstrate a near-object intervention that changes the CLF preference.
6. Certify every retained action in every low/high-mass scenario.
7. Preserve six 20-step physical rollouts without collision or infeasibility.
8. Preserve obstacle/action order, exact replay, and rigid-frame covariance.
9. Preserve uncertainty monotonicity, unsafe/physics abstention, exact bounded
   work, isolation, and hashes.
10. Keep all outputs proposal-only and nongranting.

Passing establishes finite-scenario safety for declared fixed-orientation
ellipsoid beliefs. It does not establish ellipsoid estimation, rotating-obstacle
sweeps, arbitrary convex/nonconvex shapes, occlusion completeness, latency
robustness, hardware safety, or authority.
