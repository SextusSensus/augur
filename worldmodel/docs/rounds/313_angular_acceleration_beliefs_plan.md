# Round 313 preregistration: angular-acceleration beliefs and sweeps

## Observability

One identifiable orientation observes pose only. Two observe a finite-difference
angular velocity. At least three identifiable, time-ordered orientations are
required before angular acceleration may be estimated or its covariance
contracted.

Use tangent-space innovations on `SO(3)` to estimate world angular acceleration
from consecutive angular velocities. Maintain a constant-angular-acceleration
belief with covariance and explicit statuses:

- `insufficient_angular_history` after one pose;
- `insufficient_acceleration_history` after two poses;
- `estimated_angular_acceleration` after three or more identifiable poses.

## Conservative sweep

Predict midpoint orientation with the constant-acceleration rotation vector
`omega t + 0.5 alpha t^2`. Inflate each time slice by a rotational envelope that
includes angular-velocity uncertainty, angular-acceleration uncertainty, and the
within-slice acceleration remainder. Certify all scenarios and slices as in
Round 309.

## Acceptance gates

1. Reject malformed acceleration state, covariance, clocks, and inherited
   geometry contracts.
2. Enforce the one/two/three-pose observability statuses exactly.
3. Recover constant angular accelerations about multiple axes within bounds.
4. Preserve orientation continuity and avoid sign/symmetry spikes.
5. Grow velocity/acceleration covariance during occlusion and contract only when
   the corresponding derivative becomes observable again.
6. Preserve replay and rigid-frame covariance modulo valid sign symmetries.
7. Demonstrate zero-acceleration reduction to Round 312/309.
8. Detect an accelerating rotation collision missed by constant-velocity belief.
9. Preserve bounded work, retirement, isolation, hashes, and abstention.
10. Keep all outputs proposal-only and nongranting.

Passing establishes finite-sequence constant-angular-acceleration reasoning for
identifiable triaxial ellipsoids. It does not establish jerk, arbitrary rotational
dynamics, partial views, deforming objects, hardware safety, or authority.
