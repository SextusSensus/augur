# Round 570 kinematic self-motion provider: progress

Status: sealed  
ABI: v232

## Result

ABI v232 adds the missing commanded self-motion hypothesis needed for a truthful
reach task. It converts observation-backed persistent memory, a typed Cartesian
velocity action, exact timing, an explicit actor entity, and an explicit
axis-to-component mapping into one analytic ABI v226 provider result. The result is
validated through the unified transition contract and composes through ABI v228 as a
prediction hypothesis without modifying memory.

## Verified behavior

- Robot `100` at `(1,2,3)` under `(2,-1,0.5)` m/s for two seconds reaches
  `(5,0,4)` exactly.
- Three resolved moved-effect receipts bind the actor, action, components, units,
  before/after intervals, and deltas.
- Object `200` remains position-identical, establishing actor-only motion.
- The provider result passes ABI v228 external composition while remaining a
  non-committed hypothesis with no execution authority.
- Repetition is byte-identical and input memory remains byte-identical.
- Stale memory identity, missing actor, wrong unit, duplicate component mapping,
  zero or inconsistent duration, authority-contaminated memory, and output aliasing
  fail atomically.

## Verification evidence

- Windows MSVC `/W4 /WX` focused targets: **2/2 passed**.
- Windows Release repository regression: **283/283 passed** in 160.68 s.
- Linux Ubuntu 24.04 / GCC 13.3 strict focused targets: **2/2 passed**.
- Linux repository regression: **284/284 passed** in 102.38 s.
- Linux ASan+UBSan focused targets with leak/halt checks: **2/2 passed**.
- Independent installed-SDK consumers pass on Windows and Linux and report ABI v232.
- Installed/source public-header parity: **231/231 headers identical**.
- ABI v232 public-header SHA-256:
  `07FE47EC716843A9CA2301E7D9F4AC3C9BAAE723607A9D9392742D83B63950FC`.

## Progress effect

- Core contracts/SDK: 88% -> 90% (+0.16 weighted points).
- Goal-conditioned planning/policy: 47% -> 49% (+0.16 weighted points).
- Overall: 44.26% -> **44.58%** (+0.32 points; public shorthand **45%**).

No task-benchmark, simulator, embodiment, hardware, safety, perception, training, or
deployment credit is awarded until a closed-loop consumer supplies corresponding
evidence.

## Claim boundary

The provider is exact only for its declared kinematic equation. It does not establish
dynamic feasibility, inverse kinematics, joint reachability, collision freedom,
controller stability, tracking accuracy, safety, hardware execution, learned
reasoning, or reach-task success.

Machine-readable evidence is in
`data/round-570-kinematic-self-motion-provider.json`.

