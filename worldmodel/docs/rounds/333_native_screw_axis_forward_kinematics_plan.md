# Round 333 preregistration: native screw-axis forward kinematics

Round 332 accepts world-frame body segments but does not derive them from a robot
model and joint state. Implement a fixed-capacity native kinematic tree using
SE(3) product-of-exponentials mathematics for revolute, prismatic, and fixed
joints, with no URDF parser or middleware dependency in the mathematical core.

For joint screw `S_i`, coordinate `q_i`, and home link transform `M_l`, compute
`T_l(q) = exp([S_1]q_1)...exp([S_k]q_k)M_l` over each declared ancestor path.
The model must explicitly declare joint type, axis/screw, parent, child, home
transform, limits, units, frames, and stable IDs, and output link transforms plus
world-frame capsule centerlines for one joint configuration.

The sealed harness must test:

1. analytic planar/spatial revolute, prismatic, fixed, and mixed-chain fixtures
   against an independent Python matrix-exponential reference;
2. tree branching, candidate isolation, stable link ordering, and valid storage-
   permutation invariance through stable parent/child IDs;
3. SE(3) validity, composition, inverse consistency, and global-frame covariance;
4. spatial/body Jacobians against central finite differences away from singular
   and limit boundaries under dimensioned preregistered tolerances;
5. zero-coordinate home reduction, `2π` periodicity, prismatic sign, and rejection
   of millimetres rather than implicit conversion;
6. cycles, disconnected links, duplicate IDs, invalid axes/transforms, non-finite
   coordinates, limits, overflow, and missing ancestors fail without partial output;
7. fixed-capacity, allocation-free caller-owned C ABI while v1/v2 remain intact;
8. warning-clean deterministic SDK builds and capacity timing distributions;
9. proposal-only, hardware-false, execution-false authority.

Passing may establish joint-state-to-link-pose and capsule-centerline kinematics.
It cannot establish conservative continuous joint sweeps, dynamics, torque
feasibility, self-collision, perception, ROS2/DDS, WCET, hardware safety,
deployment approval, or authority.
