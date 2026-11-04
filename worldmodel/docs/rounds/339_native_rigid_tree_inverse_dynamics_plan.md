# Round 339 preregistration: native rigid-tree inverse dynamics

Round 338 proves geometric and joint-rate feasibility but does not answer whether
the robot can generate the generalized forces required by a trajectory. Add a
fixed-capacity, allocation-free inverse-dynamics kernel for declared rigid trees.

Use a documented spatial-vector convention and the recursive Newton-Euler
algorithm. Each body must declare a stable body/joint identity, parent index,
joint type and screw axis, parent-to-body reference transform, mass in kilograms,
center of mass in metres, and a symmetric 3x3 rotational inertia about the centre
of mass in `kg m^2`. Inputs are `q`, `qdot`, `qddot`, base acceleration/gravity,
and optional bounded external body wrenches in declared frames. Output one
generalized force per active joint in `N` or `N m`, plus stable maximum-magnitude
and identity witnesses. Fixed joints transmit spatial wrench but emit no degree
of freedom.

The implementation must validate rooted-tree topology and physically admissible
inertia before computation, evaluate all bodies without dynamic allocation, and
fail without partial output. This round exposes required effort only; actuator
limit comparison and execution authority remain separate boundaries.

The sealed harness must test:

1. single revolute pendulum gravity torque and single prismatic mass force against
   closed-form analytic equations, including sign and unit conventions;
2. mixed two-link and branched-tree results against an independent double-
   precision spatial-algebra reference, including velocity-product coupling;
3. static gravity, zero gravity, zero motion, pure acceleration, and externally
   applied wrench cases with exact expected limiting-joint witnesses;
4. power consistency `tau^T qdot` against spatial body power and an independent
   finite-difference kinetic-energy identity away from discontinuities;
5. rigid frame-coordinate transformations and sibling/body storage permutations
   preserve physical generalized forces and stable identities;
6. linearity in acceleration and external wrench, gravity scaling, trajectory
   reversal identities where mathematically applicable, and deterministic ties;
7. cycles, disconnected bodies, invalid parents, duplicate IDs, non-unit axes,
   non-rigid transforms, negative/non-finite mass, non-symmetric or non-positive-
   definite inertia, unit/frame mismatch, capacity, overflow, and aliasing fail
   without modifying caller-owned output;
8. fixed-capacity/allocation-free native C ABI integration while ABIs v1-v8 and
   the relocatable offline SDK remain intact;
9. warning-clean deterministic builds and empirical timing distributions on
   serial, mixed, and maximally branched fixtures;
10. proposal-only, runtime-inactive, hardware-false, execution-false authority.

Passing may establish required generalized forces for the declared rigid-body
tree model and states. It cannot establish actuator feasibility, motor/gearbox or
thermal/electrical limits, flexible bodies, floating-base contact dynamics,
parameter identification, arbitrary closed-loop trajectories, perception,
ROS2/DDS, WCET, hardware safety, deployment, or authority.
