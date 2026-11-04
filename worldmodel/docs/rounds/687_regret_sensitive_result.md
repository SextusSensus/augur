# Round 687 regret-sensitive result

Round 687 is a verified negative development result. It does not permit G4 and does not open Round 684.

The new training corpus and its causal integrity were valid. Round 686 counterfactual data passed 18/18 checks, aggregated features passed 14/14, and training passed 15/15. Nevertheless, the new objective reduced closed-loop generalization relative to the Round 685 set ranker.

| Metric | Round 685 relational | Round 687 regret-sensitive |
|---|---:|---:|
| Epsilon-optimal rate | 0.975177 | 0.929329 |
| Mean regret | 0.012983 | 0.043049 |
| Mean advantage | 0.022982 | 0.089807 |
| Gates passed | 8/10 | 6/10 |

The higher mean advantage alongside worse regret is informative: the policy sometimes makes strongly useful choices, but it also selects avoidable high-cost actions. Weighting high-range states and directly classifying the epsilon-optimal set did not produce stable calibration on disjoint closed-loop states.

This falsifies the hypothesis that the remaining G4 gap is primarily a loss-weighting problem. Both scalar and relational value heads rely on features from the frozen Round 676 successor model. Rare contact-rich decisions can therefore be indistinguishable or misleading at the feature level even when the ranking loss is appropriate.

The required next path is physical-model repair: train a shared residual successor model on authorized candidate-transition data, measure state and task-utility accuracy specifically on contact and high-utility-range transitions, then feed corrected successor distributions into the relational decision layer. Rejected development states remain analysis-only.
