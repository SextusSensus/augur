# Round 335 preregistration: streaming trajectory-cover obstacle filter

Round 334 can generate 425 spheres for a five-link level-3 cover, exceeding the
Round 332 64-body batch. Add a native transaction that generates cover cells and
checks every generated sphere against every declared obstacle without truncation
or requiring callers to downsample the proof object.

For stationary cover sphere center `c`, radius `r`, and a bounded rotating
ellipsoid obstacle, reuse the Round 328 finite-horizon certificate with a zero-
length robot segment at `c` and robot radius `r`. Candidate safety is the
conjunction over all generated cover-sphere/obstacle pairs. Output must include
minimum margin, stable link/sphere/obstacle witness, cover sphere count, obstacle
count, and exact evaluated-pair count.

The sealed harness must test:

1. parity with independent Python cover generation plus all-pairs obstacle checks;
2. the rotation-only collision missed by endpoint chords is rejected end-to-end;
3. exact `cover_spheres * obstacles` work with no early acceptance/rejection;
4. obstacle permutation, trajectory reversal, nested refinement, stable witness,
   candidate isolation, and global-frame covariance;
5. refinement cannot reverse unsafe to safe because prior cover levels remain;
6. invalid cover or obstacle inputs, output capacity, non-finite margins, and
   arithmetic overflow fail without partial decisions;
7. fixed-capacity/allocation-free direct evaluation without the ABI-v2 64-body
   truncation, while ABI v1-v4 behavior remains intact;
8. warning-clean deterministic SDK builds and empirical scaling/timing over 425
   cover spheres and 32 obstacles;
9. proposal-only, hardware-false, execution-false authority.

Passing may establish native obstacle certification for the declared finite
linear-joint cover. It cannot establish arbitrary controller trajectories,
dynamics, self-collision, perception, ROS2/DDS, hard WCET, hardware safety,
deployment approval, or authority.
