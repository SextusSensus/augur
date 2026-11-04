# Round 685 relational set-ranker result

The shared permutation-equivariant set ranker substantially improved closed-loop decision quality, but did not satisfy all preregistered development gates. Core progress therefore remains 60%, and Round 684 remains unopened.

Training used only 864 verified training-role states. Three terminal members consumed 6,144,000 candidate examples and passed 15/15 integrity checks. Calibration used only the permitted calibration role. The model was then evaluated on 36 newly seeded on-policy episodes containing 282 decisions.

| Metric | Round 683 scalar head | Round 685 set ranker |
|---|---:|---:|
| Epsilon-optimal rate | 0.843750 | 0.975177 |
| Mean regret | 0.074241 | 0.012983 |
| Mean advantage | 0.016209 | 0.022982 |
| Acceptance gates | 4/7 | 8/10 |

The set architecture solved the pooled epsilon-optimal and behavioral-diversity requirements. It also preserved exact causal replay, pre-outcome decisions, finite outputs, and permutation consistency.

Two task-level gates remain negative. PickCube mean advantage is -0.003645. PushCube mean regret is 0.005401, narrowly above 0.005, while PegInsertionSide mean regret is 0.028495. This pattern shows that average ranking is now strong but rare costly errors remain.

Round 686 therefore retains the relational architecture and adds new training-only trajectories induced by it. The new objective directly predicts the set of actions within 0.005 of the oracle and weights states by their available utility range. This targets high-regret decisions without changing the frozen acceptance thresholds or using rejected evaluation states for training.
