# Round 602 continuous swept robot-environment collision gate: sealed progress

Status: sealed on 2026-08-17  
ABI: v247  
Package version: 2.6.0

ABI v247 composes position-consistent robot paths with native motion-inflated link-
capsule covers. Only spheres at the declared terminal refinement level participate in
the proof, avoiding the legacy behavior in which coarse cover levels permanently
dominated refined evidence. For each path interval, the system checks declared static
sphere/AABB obstacles and non-exempt robot-link pairs.

The result has three states. `SAFE` requires every terminal cover sphere to maintain
strict positive clearance. `COLLISION` requires an exact midpoint capsule-distance
witness. A nonpositive conservative cover without an exact witness is `UNRESOLVED`
and forces abstention. Thus uncertainty is not silently converted into either safety
or collision.

The nominal declared environment is certified and the 2-second candidate remains
selected. A registered obstacle located strictly between path nodes produces an exact
interior collision, proving node-only checking insufficient. A nearby case produces
unresolved abstention, and non-exempt overlapping robot capsules produce an exact
self-collision.

## Verification

- Strict Windows MSVC `/W4 /WX /permissive-` build passes.
- ABI v247 layout, integration, and invariance tests: 3/3 passed.
- Focused ABI v239--v247 chain: 20/20 passed.
- Sphere, AABB, capsule/obstacle, capsule/capsule, endpoint, interior, grazing,
  self-collision, unresolved-cover, clearance monotonicity, and all-invalid cases pass.
- Nine/17-node path refinement, obstacle permutation, and common rigid-frame rotation
  preserve the expected decision.
- Deterministic pointer-independent replay, semantic nested identities, duplicate and
  inactive obstacle/exemption data, invalid geometry, deep aliasing, immutability, and
  atomic refusal pass.
- Isolated installed-package C17 consumer builds and exits successfully.
- All 246 installed public headers are byte-identical to source.
- ABI v247 header SHA-256:
  `A91EA8C2B198D755C8C8825269AF81D704579B9DEAE9EC4BAFD99ECB69268F03`.

Score change: robot physics reasoning 75% -> 76% (+0.12 weighted), persistent
environment state 64% -> 65% (+0.10), goal-conditioned planning/policy 90% -> 92%
(+0.16), independent safety supervisor 23% -> 30% (+0.35), and end-to-end
benchmarks 64% -> 68% (+0.16). Overall moves from 65.47% to **66.36%** (public
shorthand 66%). Actual training remains 2%; the formal 60% training milestone remains
uncertified.

The collision-free claim applies only to declared robot capsules, static obstacles,
pair exemptions, piecewise-linear joint interpolation, cover remainder bounds, and
the finite path horizon. It does not prove that perception found all real obstacles,
model moving agents, establish acceleration/effort trackability, certify a safety
system, or authorize hardware, deployment, runtime, or execution.
