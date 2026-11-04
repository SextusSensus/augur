# Round 689 corrected-dynamics ranker result

Round 689 is a verified development rejection. Core progress remains 60%, G4 remains pending, and Round 684 remains unopened.

The integrated corrected-physics plus relational-ranker system passed all evidence-integrity checks and eight of ten capability gates. It produced positive advantage for every task, nonconstant choices in every episode, finite outputs, exact causal replay, and permutation-consistent decisions. It failed pooled epsilon-optimal rate and task-level regret.

| Task | Epsilon-optimal rate | Mean regret | Mean advantage |
|---|---:|---:|---:|
| PickCube-v1 | 0.989583 | 0.000315 | 0.002147 |
| PushCube-v1 | 0.829268 | 0.038651 | 0.067543 |
| PegInsertionSide-v1 | 0.916667 | 0.102443 | 0.098745 |
| Pooled | 0.916058 | 0.047570 | 0.055562 |

This result separates two hypotheses. Round 688 proved that residual physical predictions improve disjoint successor accuracy and direct utility ranking. Round 689 shows that adding a newly trained value ranker on corrected features can still distort those predictions, particularly for PushCube and PegInsertion.

The next experiment therefore removes the policy/value head entirely. The corrected physical ensemble will predict all candidate successor states; the existing goal-conditioned mathematical utility will score those futures; and the planner will choose the highest ensemble-mean predicted utility. This is a direct model-predictive decision rule and a cleaner test of physical-world reasoning.
