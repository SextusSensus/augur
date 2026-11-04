# Rounds 695–697 arbitrated physical reasoning result

The Round695 physics arbitrator passed its disjoint physical-model gate, but the subsequent Round697 closed-loop decision campaign was narrowly rejected. Verified research-to-product progress remains 60%, and the protected Round684 benchmark remains unopened.

Round695 trained a single deployable model system that combines flat residual dynamics with relational graph dynamics using four node-wise convex weights. Arbitration training used three-fold out-of-fold base predictions: every one of the 16,128 fusion-training candidates was predicted by flat and graph models that excluded its fold. Six base runs and three arbitration runs reached fixed terminal checkpoints. Training verification passed 16 of 16 checks.

On 2,304 new candidate transitions, Round695 passed all six physical gates:

| Metric | Flat residual | Arbitrated model | Result |
|---|---:|---:|---|
| Masked state MAE | 0.004814 | 0.004261 | improved |
| Epsilon-optimal action rate | 0.920139 | 0.934028 | improved |
| Mean selected-action regret | 0.061223 | 0.039294 | improved |

Every task improved on at least two of the three metrics. The independent evaluation verifier passed 15 of 15 checks and authorized closed-loop integration.

Round696 then aborted on the first pre-outcome candidate-permutation check because CPU row ordering changed a score by 2.866e-6, above the unchanged 1e-6 tolerance. No environment action was dispatched. Those seeds were treated as opened. A parameter-free candidate-local implementation repair evaluated each physical candidate in an identical replicated batch. It achieved exactly zero permutation error on the frozen preflight, and Round697 used fresh seeds.

Round697 achieved 96.01% epsilon-optimal decisions, positive advantage for every task, pooled regret 0.004996, exact replay, exact causal ordering, and exact permutation consistency. It passed 8 of 10 G4 gates. PickCube mean regret was 0.006823 rather than at most 0.005, and 34 of 36 rather than all 36 episodes selected multiple distinct actions.

The Pick failure was dominated by one rare regret of 0.56832 whose arbitration uncertainty was only 0.00158. A frozen post-campaign sweep showed that ordinary ensemble-uncertainty penalties from 0 to 4 do not repair Pick regret. Therefore scalar uncertainty tuning is rejected as the next step. The next hypothesis must model failure not visible to within-arbitrator variance: cross-model disagreement-aware robust branching or a genuine two-step causal rollout. Round697 traces are analysis-only and may not train or calibrate that model.

