# Round 568 goal-directed velocity candidate generation: progress

Status: sealed  
ABI: v231

## Result

ABI v231 regenerates a small deterministic velocity-action set from the exact latest
persistent memory, physical position goal, and declared embodiment axis IDs. The
reference set includes optional hold, signed active-axis probes, and one normalized
goal-direction action, with exact duplicate removal and a maximum of eight actions.

## Verified behavior

- From a 3D error vector `(1,2,2)` and speed 3 m/s, the normalized goal action is
  exactly `(1,2,2)` m/s alongside hold and six signed-axis probes.
- At the goal, the zero goal-direction candidate is omitted and duplicate removal is
  reported.
- In one dimension, the goal-direction action duplicates the positive-axis probe and
  the canonical set contains exactly hold, negative, and positive actions.
- Every action carries the declared axis IDs, metre-per-second units, embodiment,
  action space, clock, and `[current_tick,current_tick+horizon]` interval.
- Repetition is byte-identical. Invalid axes, speed, stale identities, missing target,
  and aliasing fail atomically.

## Verification evidence

- Windows MSVC `/W4 /WX` focused targets: **2/2 passed**.
- Windows Release repository regression: **280/280 passed**.
- Linux Ubuntu 24.04 / GCC 13.3 strict focused targets: **2/2 passed**.
- Linux repository regression: **281/281 passed**.
- Linux ASan+UBSan focused targets with leak/halt checks: **2/2 passed**.
- Independent installed-SDK consumers pass on Windows and Linux and report ABI v231.
- Installed/source public-header parity: **230/230 headers identical**.
- ABI v231 public-header SHA-256:
  `0E739E84D48D19ACCD4F0F672A221242BC9D9EBBE396E3FBE632E942B12B0FF1`.

## Claim boundary

This round proves deterministic finite candidate regeneration. It does not prove the
set complete, adaptive, dynamically feasible, collision-free, safe, selected,
optimal, controlled, hardware-approved, deployed, runtime-active, or executed.

Machine-readable evidence is in
`data/round-568-goal-directed-velocity-candidates.json`.

