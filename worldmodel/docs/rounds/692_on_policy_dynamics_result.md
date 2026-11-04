# Round 692 on-policy physical-model result

Round 692 is a verified development rejection, but it materially improved the direct planner. Core progress remains 60% and Round 684 remains unopened.

Adding 4,608 direct-planner-induced physical transitions raised epsilon-optimal rate from 0.901099 to 0.947761 and restored nonconstant action choices in all 36 episodes. PushCube passed both its epsilon-rate and mean-regret thresholds. The pooled result narrowly missed 0.95, while PegInsertion remained the dominant source of regret.

| Task | Epsilon-optimal rate | Mean regret | Mean advantage |
|---|---:|---:|---:|
| PickCube-v1 | 0.989583 | 0.008435 | 0.014037 |
| PushCube-v1 | 0.960526 | 0.004787 | 0.096781 |
| PegInsertionSide-v1 | 0.895833 | 0.090830 | 0.104836 |
| Pooled | 0.947761 | 0.036915 | 0.070027 |

An analysis-only uncertainty sweep tested penalties from 0 to 4. Selected uncertainty correlated with regret at 0.3102, but no penalty improved epsilon-optimal rate on the fixed recorded states. Therefore uncertainty tuning is not the next repair.

The residual model is a flat MLP over a flattened physical state. Peg insertion is dominated by relational pose, orientation, contact, and hole-frame geometry. The next physical model should preserve the four-node structured representation and explicitly pass messages along object relations. It will remain shared across tasks and embodiments, with no visual input or task-specific dynamics head.
