# Round 693 relational graph-dynamics result

Round 693 is a verified development rejection with a meaningful scientific gain. Core research-to-product progress remains 60%, Round 694 integration is forbidden, and the protected Round 684 acceptance benchmark remains unopened.

The frozen three-member graph ensemble was trained for 18,000 optimizer steps over 9,216,000 sampled candidate transitions. It uses four structured physical nodes, twelve directed relational edges, two rounds of shared message passing, quaternion-aware loss, and no visual input. Training and implementation verification passed 14 of 14 checks.

The disjoint evaluation contained 36 episodes, 288 decision states, and 2,304 candidate transitions at seed base 693500. Reset, live restore, and live branch errors were all exactly zero. These evaluation transitions are permanently forbidden from training.

| Metric | Round 691 flat residual | Round 693 graph residual | Direction |
|---|---:|---:|---|
| Masked successor-state MAE | 0.007532 | 0.007262 | improved |
| Epsilon-optimal action rate | 0.920139 | 0.937500 | improved |
| Mean selected-action regret | 0.021568 | 0.017264 | improved |

The aggregate hypothesis was supported: explicit relational structure improved physical prediction and action ranking. The strict integration hypothesis was not fully supported. PushCube improved on all three primary metrics and PegInsertion improved on two, but PickCube improved on none. Pick was already near the ranking ceiling and the graph model marginally worsened its state error and regret. The graph network's normalized-coordinate permutation error was 5.126e-6, above the preregistered 1e-6 numerical tolerance.

Four of six acceptance gates passed. Independent verification passed all 15 evidence checks and denied Round 694 integration. The result must not be weakened into a pass after observation.

The next hypothesis is a single learned physics-arbitration model that combines complementary flat and relational residual predictions. Its fusion rule must be learned only from the existing training corpus using out-of-fold base predictions, frozen before a new disjoint evaluation, and shared inside one deployable model system. Round 693 evaluation records may motivate this architecture but may not fit its parameters, choose its checkpoint, or select its thresholds.

