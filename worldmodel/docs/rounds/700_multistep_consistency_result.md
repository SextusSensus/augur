# Round 700 multistep-consistency result

Round700 is a verified physical-gate rejection. Research-to-product progress remains 60%, Round701 closed-loop testing is forbidden, and Round684 remains unopened.

The training corpus contained 504 exact adjacent two-action sequences from 72 training-only Round691 episodes. Every first action, second action, adjacent state, and true terminal state was independently traced to the source tensor with zero adjacency error. Target verification passed 13 of 13 checks.

Three relational correction members trained for 18,000 fixed terminal optimizer steps. Training verification passed 12 of 12 checks. No evaluation record was accessed during target construction or training.

The disjoint evaluation contained 252 sequences from 36 new episodes with exact simulator replay. The correction slightly improved overall masked terminal-state MAE from 0.023728 to 0.023642. However, absolute terminal utility error worsened from 0.241423 to 0.409995, and quaternion error worsened from 0.001550 to 0.001891. Pick and Push improved only raw state MAE; Peg improved none of the three primary metrics. The model passed 2 of 5 physical gates. Independent result verification passed 15 of 15 evidence checks and denied Round701 integration.

The failure is consistent with narrow selected-action coverage and objective imbalance. The 504 sequences cover only the action pairs chosen by one training policy. They do not cover counterfactual combinations of plausible first and second actions. A low average coordinate loss can therefore overfit selected trajectories while degrading task-relevant orientation and utility under new action pairs.

The next required dataset is counterfactual action-pair branching: from each fresh training-only initial state, execute eight feasible first actions and, from each resulting state, eight feasible second actions. This produces 64 causal terminal branches per state and directly covers the action-pair space required by depth-two planning. Round700 evaluation sequences remain forbidden from aggregation.

