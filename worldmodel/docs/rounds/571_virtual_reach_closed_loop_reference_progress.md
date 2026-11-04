# Round 571 virtual reach closed-loop reference: progress

Status: sealed  
Composition: public ABIs v196 and v227-v232

## Result

The shared closed-loop reference now runs two physically distinct tasks. Push
observes and targets object `200` through the two-entity kinematic-push reference;
reach observes and targets robot `100`, builds ABI v232 actor self-motion provider
results, and composes them through ABI v228. Both use the same persistent-memory,
candidate-generation, minimax, virtual-effect, observation-feedback, replanning, and
termination infrastructure.

## Verified behavior

- Nominal reach moves robot `100` from 0 m to 5 m in three one-second cycles.
- At least one nonterminal cycle performs fresh robot observation, persistent-memory
  update, ABI v230 progress classification, and replanning.
- A 50% reduction of the second applied reach action is observed and recovered within
  four cycles.
- A two-cycle reach budget reports incomplete and never promotes a predicted third
  cycle to success.
- Nominal, disturbed, and budget-limited reach executions are byte-identical across
  repetition.
- Reach trace rows name target `100` and external-provider semantics; push rows name
  target `200` and kinematic-push semantics.
- The final reach state leaves object `200` at 0 m; the final push state leaves robot
  `100` at 0 m. Existing Round 569 push success, recovery, budget, and replay gates
  remain passing.

## Verification evidence

- Windows MSVC `/W4 /WX` focused combined reference: **1/1 passed**.
- Windows Release repository regression: **283/283 passed** in 159.85 s.
- Linux Ubuntu 24.04 / GCC 13.3 strict focused combined reference: **1/1 passed**.
- Linux repository regression: **284/284 passed** in 100.51 s.
- Linux ASan+UBSan focused combined reference with leak/halt checks: **1/1 passed**.

## Progress effect

- Persistent environment state: 47% -> 49% (+0.20 weighted points).
- Goal-conditioned planning/policy: 49% -> 54% (+0.40 weighted points).
- Simulator/hardware integration: 15% -> 19% (+0.20 weighted points).
- End-to-end benchmarks: 15% -> 23% (+0.32 weighted points).
- Overall: 44.58% -> **45.70%** (+1.12 points; public shorthand **46%**).

No credit is awarded to cross-robot embodiment breadth, inverse kinematics,
collision safety, hardware, perception, training, learned validation, or deployment.

## Claim boundary

This is a one-dimensional point-body virtual reach. It does not prove articulated
arm reaching, inverse kinematics, dynamic feasibility, collision avoidance,
trajectory tracking, controller stability, real perception, safety, hardware
execution, learned competence, or generalization. The 50% coherent-simulation
milestone remains unmet until grasp/place and obstacle tasks plus a second materially
different embodiment also run end to end.

Machine-readable evidence is in
`data/round-571-virtual-reach-closed-loop-reference.json`.

