# Round 335: streaming trajectory-cover obstacle filter

## Result

Accepted: **PASS, 9/9 preregistered gates**.

The sealed artifact is
`data/round-335-streaming-trajectory-cover-obstacle-filter.json`.

## Integrated result

ABI v5 now generates the complete nested joint-trajectory cover and certifies
every cover sphere against every declared bounded rotating obstacle in one native,
fixed-capacity transaction. It bypasses ABI v2's 64-body limit without truncating
or downsampling the proof object. The candidate decision includes minimum margin,
stable link/sphere/obstacle witness, cover size, obstacle count, and exact work.

Three end-to-end fixtures match independent Python cover generation plus all-pairs
geometry with exactly zero margin error. The rotation-only half-circle collision
missed by endpoint chords remains rejected. Obstacle permutation, trajectory
reversal, nested refinement, stable candidate identity, and global-frame
covariance hold; measured covariance margin error is zero.

At five links, level 3, and 32 obstacles, the transaction generates `425` spheres
and evaluates all `13,600` pairs. Sampled generation-plus-filter time is
`35.613 ms` median and `36.342 ms` p99. This is empirical timing, not WCET.
Six null, non-finite, empty, invalid-geometry, duplicate-ID, and alias vectors
fail without modifying result or summary. ABI v1-v4 remain intact.

## Claim boundary

This establishes external-obstacle certification for the declared finite linear-
joint cover. It does not establish self-collision, arbitrary controller paths,
dynamics, perception, ROS2/DDS, hard WCET, hardware safety, deployment, or authority.
