# Round 338 preregistration: joint-rate and acceleration feasibility

Round 337 certifies geometry but a collision-free interpolation may demand
unachievable joint velocities or accelerations. Add a dimensioned time
parameterization contract for the same linear joint path.

For normalized interpolation `q(s)=q0+s(q1-q0)` with duration `T` and a declared
scalar progress law `s(t)`, compute exact per-joint extrema of
`qdot=(q1-q0) sdot` and `qddot=(q1-q0) sddot`. Support only explicitly enumerated
profiles whose derivative extrema are analytically encoded: constant velocity
and cubic smoothstep. Reject implicit or sampled-only profiles.

The certificate must report minimum feasible duration from velocity limits,
acceleration limits, and their conjunction; per-joint limiting IDs/ratios; chosen
duration; profile; units; and exact pass/fail. Fixed joints must remain zero.
This rate certificate must compose atomically with Round 337 geometry without
granting execution authority.

The sealed harness must test:

1. analytic constant-velocity and cubic-smoothstep extrema against independent
   symbolic formulas for revolute, prismatic, mixed, fixed, and zero-motion joints;
2. all outcomes: feasible, velocity-only violation, acceleration-only violation,
   both violations, and geometric-only violation;
3. exact minimum-duration scaling under joint displacement, limit, and time-unit
   transformations;
4. trajectory reversal, joint/link storage permutation, stable limiting-joint tie
   rules, candidate/model/trajectory identity, and no cross-candidate leakage;
5. chosen duration exactly at, below, and above analytic boundaries;
6. unknown profiles, non-positive duration/limits, unit mismatch, non-finite
   values, fixed-joint motion, duplicates, capacity/overflow, and aliasing fail
   without partial rate or unified output;
7. fixed-capacity/allocation-free ABI integration while v1-v7 remain intact;
8. warning-clean deterministic SDK builds and empirical timing distributions;
9. proposal-only, hardware-false, execution-false authority.

Passing may establish kinematic rate/acceleration feasibility for declared time-
parameterized linear paths. It cannot establish torque feasibility, coupled rigid-
body dynamics, actuator thermal/electrical limits, contacts, arbitrary controller
paths, ROS2/DDS, WCET, hardware safety, deployment, or authority.
