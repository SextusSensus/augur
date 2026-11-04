# Round 718: member-median one-step decision result

Round 718 is a verified development rejection. Core research-to-product progress
remains **60%**, G4 remains pending, and protected Round 684 seeds remain unopened.

The preregistered candidate replaced the Round 695 arbitrator ensemble mean with the
coefficient-free median of its three member utilities. It changed no learned weights,
used no task-specific head, and evaluated 36 fresh closed-loop episodes containing
288 decisions.

All 10 integrity checks passed. Seven of ten G4 gates passed. The pooled true
advantage remained positive (`0.046902`), every task's mean advantage was positive,
and all finite-value, causal-freeze, permutation, and exact-replay checks passed. The
epsilon-optimal rate (`0.930556`), per-task regret, and all-episodes-nonconstant gates
failed.

| Task | Mean regret | Mean true advantage | Epsilon-optimal rate |
|---|---:|---:|---:|
| PickCube-v1 | 0.000751 | 0.004960 | 0.979167 |
| PushCube-v1 | 0.002600 | 0.035300 | 0.968750 |
| PegInsertionSide-v1 | 0.125489 | 0.100446 | 0.843750 |

The experiment isolates two regimes. Median aggregation brings Pick and Push below
the strict `0.005` taskwise regret threshold, supporting the hypothesis that their
remaining tail errors included isolated member optimism. Peg degrades substantially,
so its rare errors are not repaired by robust aggregation and are consistent with
shared contact-model bias. The next repair should preserve median aggregation for
Pick/Push and learn a task-conditioned, permutation-equivariant contact action ranker
for Peg using training-role counterfactuals only. Round 718 outcomes may motivate
that architecture but may not train it or select numeric hyperparameters.

Independent evidence ID:
`6091ca42912f329d4f388cc294331ad55831791860b05e64915ccb77b4e9299e5`.

