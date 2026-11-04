# Round 333: native screw-axis forward kinematics

## Result

Accepted: **PASS, 10/10 preregistered gates**.

The sealed artifact is
`data/round-333-native-screw-axis-forward-kinematics.json`.

## Mathematical and native result

A fixed-capacity ABI-v3 evaluator now maps a declared rigid joint tree and joint
coordinates to stable-ID-ordered world-frame link transforms, capsule centerlines,
and spatial/body Jacobians using the SE(3) product of exponentials. Revolute,
prismatic, fixed, mixed serial, and branched fixtures are covered. Joint and link
storage permutations do not change ordered results.

Against an independent Python implementation, maximum transform and capsule
errors are exactly zero and maximum analytic Jacobian error is `1.11e-16`.
Central finite-difference errors are `4.996e-11` for spatial Jacobians and
`1.101e-10` for body Jacobians, below the preregistered `2e-8` threshold. SE(3)
inverse/composition error is `1.11e-16`; global-frame covariance error is
`4.44e-16`; zero-coordinate home reduction is exact; `2*pi` periodicity error is
`3.67e-16`.

Eleven null, unit, limit, duplicate, invalid screw/transform, disconnected,
cyclic, missing-ancestor, capacity, and alias vectors fail without partial output.
ABI-v3 config/joint/link/coordinate/result/summary sizes are
`160 / 112 / 208 / 32 / 3280 / 288 bytes` on x64. The five-link/four-joint fixture
evaluates in `72.95 us` sampled median and `126.047 us` p99. This is not WCET.

## Claim boundary

This establishes rigid-tree forward kinematics for a single configuration. It
does not establish a conservative continuous sweep between configurations,
dynamics, torque feasibility, self-collision, perception, ROS2/DDS, hard WCET,
hardware safety, deployment approval, or authority.
