# Round 337: unified geometric trajectory certificate

## Result

Accepted: **PASS, 9/9 preregistered gates**.

The sealed artifact is
`data/round-337-unified-geometric-trajectory-certificate.json`.

## Unified result

ABI v7 atomically composes the complete ABI-v5 external-obstacle certificate and
ABI-v6 self-collision certificate from the same model, trajectory, candidate,
cover level, units, and frames. The unified rule is
`safe = external_safe AND self_safe`. Blocking domains encode none, external,
self, or both while both immutable subcertificates retain their own margins,
witnesses, cover counts, and exact work.

All four truth-table outcomes `[0,1,2,3]` pass. Neither subsystem short-circuits:
even a blocked first domain does not suppress the other's evidence. Candidate and
cover counts agree across subcertificates. Permutation, reversal, identity, and
nested-refinement checks pass. Five invalid/one-domain/identity/alias vectors
leave the unified record and both embedded subcertificates untouched.

The level-3 fixture contains `255` spheres, performs `255` external checks and
`9,195` self checks, and completes in `862.05 us` sampled median and `968.161 us`
p99. ABI-v7 certificate/summary sizes are `216 / 40 bytes`. Timing is not WCET.

## Claim boundary

This establishes one coherent geometric proposal certificate for declared linear
joint paths. It does not establish joint-rate/acceleration feasibility, dynamics,
torques, arbitrary controller paths, perception, ROS2/DDS, WCET, hardware safety,
deployment approval, or authority.
