# Round 572 memory/candidate obstacle admissibility: progress

Status: sealed  
ABI: v233

## Result

ABI v233 binds observation-backed ABI v227 memory and ABI v231 typed velocity
candidates to the existing swept action/ellipsoid obstacle filter. It maps exact
stationary axis-aligned obstacle entities and actor motion into the filter's native
geometry, publishes one blocker/margin receipt per candidate, and carries forward
only byte-exact safe actions in canonical input order.

## Verified behavior

- A direct `+x` action through obstacle `300` is blocked while hold and lateral
  `+y` remain admissible.
- Positive strict-clearance epsilon rejects nominal tangency; zero epsilon preserves
  the underlying kernel's nonpenetration/tangency behavior.
- When the actor begins inside the obstacle envelope, all candidates are blocked and
  the contract publishes an explicit empty admissible set without fallback.
- Every receipt binds input index, action ID, evaluated-obstacle count, margin, and
  blocker identity.
- Filtering performs no prediction, goal ranking, action selection, control, safety
  authorization, or execution.
- Memory and candidate inputs remain byte-identical and repetition is byte-identical.
- Stale lineage, actor-equal obstacle, moving/rotated/uncertain obstacle, invalid
  mapping, and output aliasing fail atomically.

## Verification evidence

- Windows MSVC `/W4 /WX` focused targets: **2/2 passed**.
- Windows Release repository regression: **285/285 passed** in 155.96 s.
- Linux Ubuntu 24.04 / GCC 13.3 strict focused targets: **2/2 passed**.
- Linux repository regression: **286/286 passed** in 99.11 s.
- Linux ASan+UBSan focused targets with leak/halt checks: **2/2 passed**.
- Independent installed-SDK consumers pass on Windows and Linux and report ABI v233.
- Installed/source public-header parity: **232/232 headers identical**.
- ABI v233 public-header SHA-256:
  `02A5C8D5A596FDF6256BB523D89754B14A9E260BFDED1E7B68C0F0165B2168FD`.

## Progress effect

- Core contracts/SDK: 90% -> 92% (+0.16 weighted points).
- Goal-conditioned planning/policy: 54% -> 58% (+0.32 weighted points).
- Independent safety supervisor: 20% -> 23% (+0.15 weighted points).
- Overall: 45.70% -> **46.33%** (+0.63 points; public shorthand **46%**).

No persistent-state, simulator, task-benchmark, embodiment, hardware, perception,
training, or deployment credit is awarded in this adapter round.

## Claim boundary

The result is local admissibility inside an exact stationary axis-aligned reference
domain, not global collision freedom or safety authorization. It does not prove path
existence, moving-obstacle prediction, articulated clearance, dynamic feasibility,
tracking, hardware execution, or obstacle-task success.

Machine-readable evidence is in
`data/round-572-memory-candidate-obstacle-admissibility.json`.
