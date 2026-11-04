# Round 304 preregistration: uncertain swept-volume barriers

## Mathematical contract

Represent each robot body by a declared bounding-sphere radius and each perceived
free-space obstacle by a persistent ID, center/velocity estimate, covariance,
radius estimate, and uncertainty. Over one physical transition, use the relative
segment

`r(tau) = (p0-c0) + tau[(p1-c1)-(p0-c0)]`, `tau in [0,1]`,

and compute its exact minimum Euclidean norm. Require every scenario to satisfy

`min_tau ||r(tau)|| >= r_body + r_object + margin + uncertainty_inflation`.

Inflation uses the declared confidence multiplier applied to the largest center
and velocity covariance directions and radius standard deviation. This checks
the entire sampled-data sweep, not only the terminal state.

## Acceptance gates

1. Reject malformed IDs, body references, radii, margins, covariances, and
   non-PSD uncertainty.
2. Reproduce analytic segment-distance fixtures for interior and endpoint minima.
3. Demonstrate a near-obstacle intervention where unconstrained CLF feedback is
   rejected and another jointly certified action is selected.
4. Certify every obstacle against every physical scenario over the full sweep.
5. Preserve six 20-step free-space rollouts without collision or hidden
   infeasibility.
6. Detect a mid-segment collision that endpoint-only checking would miss.
7. Demonstrate conservative uncertainty inflation and unsafe-initial abstention.
8. Preserve obstacle/action order, world-frame covariance, and exact replay.
9. Preserve exact bounded work, input isolation, hashes, and physics-failure
   abstention.
10. Keep every output proposal-only and nongranting.

Passing establishes finite-scenario spherical swept-volume safety for declared
obstacle beliefs. It does not establish shape reconstruction, nonconvex robot
geometry, occlusion completeness, long-horizon moving-obstacle prediction,
latency robustness, hardware safety, or authority.
