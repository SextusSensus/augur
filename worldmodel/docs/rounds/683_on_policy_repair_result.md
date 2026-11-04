# Round 683 on-policy repair result

## Result

The on-policy data repair was implemented correctly but did **not** pass development acceptance. Core progress remains 60%, G4 remains pending, and the frozen Round 684 acceptance seeds remain unopened.

The repaired shared head trained for 9,000 optimizer steps across three independently initialized members. Training integrity passed 16/16 checks. Evaluation used 96 disjoint Round 683 development-test states exactly once and was independently recomputed with 15/15 verification checks.

| Metric | Result | Requirement | Verdict |
|---|---:|---:|---|
| Epsilon-optimal rate | 0.843750 | at least 0.95 | fail |
| Mean regret | 0.074241 | per-task means at most 0.005 | fail |
| Maximum regret | 3.444700 | diagnostic | heavy-tail failure |
| Mean advantage | 0.016209 | positive | pass |
| PickCube mean advantage | -0.036017 | nonnegative | fail |
| Candidate permutation error | 0.0 | at most 0.000001 | pass |

## Interpretation

On-policy aggregation fixed the state-source mismatch in the training corpus, but it did not fix the ranking mechanism. The current head maps each candidate to a scalar independently. It has no learned representation of how one candidate compares with the other seven candidates in the same decision. Pairwise and listwise losses encourage ranking during training, but the architecture itself remains candidate-independent.

This matters because most candidate utilities are tied or nearly tied while a small number of mistakes have very large regret. A model can obtain many locally correct or harmless decisions while still choosing a catastrophic outlier. The next architecture should therefore consume the complete feasible candidate set and produce all scores jointly with exact permutation equivariance.

The proposed next component is a shared set ranker: encode every candidate with the same network, aggregate candidate context using symmetric operations such as mean and maximum, and score each candidate using its encoding plus the shared context. It remains one model across all tasks and embodiments. It does not add visual processing, world generation, task-specific heads, or hardware requirements.

Round 683 development-test examples are now analysis-only. They cannot be used for training, calibration, checkpoint selection, or future acceptance. A relational candidate-set model must be frozen before receiving a new disjoint development evaluation.
