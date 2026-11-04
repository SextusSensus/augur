# Round 573 virtual obstacle-detour closed loop: progress

Status: sealed  
ABI: v234  
Composition: public ABIs v196, v227-v234

## Result

The system now completes a deterministic 2D point-robot obstacle detour without a
scripted execution path. ABI v234 derives upper/lower corner routes from accepted
persistent robot/obstacle state and the final goal, publishes the selected route and
local subgoal, and exposes explicit non-authority fields. The closed loop observes
both robot and obstacle, generates candidates, filters them with ABI v233, predicts
only admissible actions, selects with ABI v229, applies one virtual action, observes
again, evaluates feedback, and advances the route phase.

## Verified task evidence

- A separate final-goal probe proves the positive-x/direct-goal candidate is blocked
  by obstacle `300`; it is never executed.
- The nominal trial chooses the ABI v234 upper route under the exact equal-length tie,
  uses lateral motion, and reaches `(5,0)` in **3 cycles**.
- The independently inflated-box segment check passes for every applied segment.
- A 50% reduction of the second applied action is observed and recovered in
  **4 cycles** without collision.
- A two-cycle budget terminates incomplete after exactly **2 cycles**.
- An enclosing obstacle yields zero admissible actions and terminates without an
  applied action after **1 filter cycle**.
- Nominal, disturbed, limited, and all-blocked traces are byte-identical on replay.
- Both robot `100` and obstacle `300` receive fresh structured observations on every
  applied cycle; stale/occluded obstacle geometry is not treated as active evidence.
- Prior Round 571 reach/push behavior remains green in the complete regression.

## ABI v234 evidence

- Direct, upper, lower, entry, exit, and final route outputs are exercised.
- Upper-route equality uses an explicit deterministic tie break.
- Inflated bounds, both route lengths, entry/exit waypoints, final-goal lineage, and
  derived-subgoal identity are published.
- Stale memory identity, moving obstacle, rotated obstacle, invalid clearance, and
  output aliasing fail atomically.
- The ABI reports planning performed but leaves global-path proof, collision freedom,
  safety, controller, hardware, deployment, runtime, and execution authorization false.

## Verification evidence

- Windows MSVC `/W4 /WX` focused targets: **3/3 passed**.
- Windows Release repository regression: **288/288 passed** in 162.84 s.
- Ubuntu 24.04 / GCC 13.3 strict focused targets: **3/3 passed**.
- Linux repository regression: **289/289 passed** in 96.93 s.
- Linux ASan+UBSan focused targets: **3/3 passed**.
- Independent installed-SDK consumers pass on Windows and Linux and report ABI v234.
- Installed/source public-header parity: **233/233 headers identical**.
- ABI v234 public-header SHA-256:
  `2CCFD065BE528CF176AFA918378ED1D82A360F3D5B19669FC68C290854760BA6`.

## Progress effect

- Core contracts/SDK: 92% -> 94% (+0.16 weighted points).
- Persistent environmental state: 49% -> 52% (+0.30).
- Goal-conditioned planning/policy: 58% -> 65% (+0.56).
- Simulator integration: 19% -> 24% (+0.25).
- End-to-end benchmarks: 23% -> 33% (+0.40).
- Overall: 46.33% -> **48.00%** (+1.67 points; public shorthand **48%**).

No safety-supervisor credit is awarded for benchmark-only independent checking. No
physics/contact, second-embodiment, perception-adapter, hardware, training, learned
validation, deployment, or onboarding credit is awarded.

## Claim boundary

This is one exact stationary axis-aligned point-body scene, not complete global path
planning. It does not prove moving-obstacle reasoning, articulated clearance,
dynamic feasibility, controller tracking, runtime safety, perception quality,
hardware success, learned competence, or generalization. The 50% milestone remains
unmet because grasp/place and a second materially different embodiment are absent.

Machine-readable evidence is in
`data/round-573-virtual-obstacle-detour-closed-loop.json`.
