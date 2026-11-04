# Round 738: near-tie decision repair progress

Round 738 froze the verified Round 736 dynamics subsystem and trained three decision
repairs for 6,000 steps each. Training verification passed 15/15 checks, including
byte-exact preservation of every dynamics parameter and isolation from all selection
and calibration roles.

A fresh simulator corpus contains 32 episodes, 256 states, and 2,048 exact
counterfactual transitions. Corpus verification passed 14/14 with zero reset,
restore, and branch errors.

Fresh selection rejected the repair as an improvement:

| Aggregation | Epsilon-optimal rate | Mean regret |
|---|---:|---:|
| Mean | 0.9453125 | 0.107568 |
| Median | 0.9375000 | 0.105178 |
| Lower confidence bound | 0.9375000 | 0.105178 |

Mean was frozen by the preregistered ordering rule, and independent selection
verification passed 9/9.

Fresh calibration then confirmed the regression:

| Gate | Result | Requirement | Verdict |
|---|---:|---:|---|
| Epsilon-optimal rate | 0.9140625 | >= 0.97 | fail |
| Mean regret | 0.311755 | <= 0.01 | fail |
| Transition error ratio | 0.619518 | <= 0.90 | pass |
| Success calibration error | 0.000000033 | <= 0.10 | pass |

Independent calibration verification passed 10/10 and sealed the rejection under
evidence `7791d5feef3a7ed20189b3a4c1c3f3c08d73ed1b9a19cd4f22d6b9ed652f5624`.
Outer collection remains denied.

The result shows that aggressively reweighting near-tie states damages broader action
ranking. The eventual repair needs multi-objective retention or constrained updates,
not wholesale decision-head fine-tuning.

Progress remains **60%**.
