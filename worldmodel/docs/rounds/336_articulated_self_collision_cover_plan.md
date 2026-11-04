# Round 336 preregistration: articulated self-collision cover

Round 335 certifies robot-cover spheres against external obstacles but does not
check robot links against each other. Add a declared self-collision matrix and a
conservative pairwise cover test over links belonging to the same candidate.

For two capsule-cover spheres `A` and `B` whose temporal cells overlap, reject
when `||c_A-c_B|| <= r_A+r_B`, unless their stable link pair is explicitly disabled
by the robot's self-collision matrix. Same-link pairs and declared adjacent-link
pairs may be disabled, but disabling must be explicit, symmetric, duplicate-free,
and cannot be inferred from storage order. Non-overlapping temporal cells must not
be compared as simultaneous configurations.

The result must report stable blocking link pair, sphere pair, overlapping time
interval, signed separation, cover-sphere count, enabled pair count, and exact
evaluated work. External-obstacle and self-collision decisions must compose by
conjunction without granting execution authority.

The sealed harness must test:

1. independent Python parity for folding planar, spatial crossing, prismatic,
   adjacent-exempt, branched, and near-boundary link pairs;
2. dense sampled true self-collisions are rejected and dense separated paths do
   not expose false-negative cover decisions;
3. link/storage permutation, trajectory reversal, global-frame covariance, stable
   witness tie rules, and candidate isolation;
4. only overlapping temporal cells are compared, with exact pair/work accounting;
5. explicit symmetric exemptions affect only declared link pairs and cannot exempt
   unknown, duplicate, same-order-only, or cross-candidate links;
6. refinement cannot reverse unsafe to safe under the nested cover;
7. invalid matrices, topology, capacity, non-finite spheres, arithmetic overflow,
   and aliasing fail without partial decisions;
8. fixed-capacity/allocation-free ABI integration while v1-v5 remain intact;
9. warning-clean deterministic SDK builds and empirical scaling/timing;
10. proposal-only, hardware-false, execution-false authority.

Passing may establish conservative self-collision rejection for declared linear
joint paths and collision matrices. It cannot establish arbitrary controller
paths, dynamics, deformable bodies, perception, ROS2/DDS, hard WCET, hardware
safety, deployment approval, or authority.
