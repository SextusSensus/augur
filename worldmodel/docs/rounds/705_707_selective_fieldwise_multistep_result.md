# Rounds 705–707 selective multistep correction result

Rounds 705 and 707 establish that learned multistep residuals contain useful physical information, but neither candidate satisfies the preregistered cross-task release condition. Verified research-to-product progress remains 60%. Round 708 closed-loop evaluation is not authorized, and the protected Round 684 acceptance seeds remain unopened.

Round 705 trained three fold-excluded correction models and three node-wise shrinkage gates using 2,808 training-only two-step sequences. Out-of-fold construction prevents a gate from learning on in-sample correction predictions. Training verification passed 18 of 18 checks. On 252 fresh sequences, node-wise selection improved overall state MAE from 0.020998 to 0.018784 and utility error from 0.158507 to 0.141245, but quaternion error increased from 0.000887 to 0.000915. Pick improved three of three metrics, Push two of three, and Peg one of three. The candidate passed three of five acceptance gates and was rejected.

Round 707 separated each node's non-quaternion and quaternion correction strengths. Three fieldwise gates trained for 4,000 steps each from the same leakage-free out-of-fold predictions; no evaluation record entered training. Training verification passed 12 of 12 checks.

The fresh Round 707 campaign contains 36 episodes, 288 states, and 252 adjacent two-step sequences. Reset, restore, and branch replay errors are exactly zero. Against recursive prediction, fieldwise correction improved all three overall metrics:

- masked terminal-state MAE: 0.022877 to 0.020660;
- absolute terminal-utility error: 0.185373 to 0.183299;
- actor quaternion geodesic error: 0.002313 to 0.002306.

Pick and Push each improved all three metrics. Peg improved state MAE from 0.018575 to 0.015979, but utility error worsened from 0.309966 to 0.337776 and quaternion error worsened from 0.000599 to 0.000617. Therefore the per-task two-of-three gate failed: four of five gates passed, the candidate was rejected, and Round 708 remains closed. Independent verification recomputed and validated 15 of 15 evidence checks (`e354c5f26b42b2d5913fa0bcb081533a14f13fb6e7bf3aafc6d2c4e804ba5d6b`).

The conclusion is narrower than “multistep correction failed.” Selective correction generalized across all aggregate metrics and two complete tasks. The remaining failure is task-critical coupling in Peg: lower generic state error does not guarantee lower task utility or orientation error. The next candidate must be selected entirely from training-only out-of-fold evidence and must impose task-wise Pareto safety, including an explicit fallback to recursive dynamics when correction cannot demonstrate held-out benefit. Round 707 evaluation data is permanently forbidden from training or candidate selection.
