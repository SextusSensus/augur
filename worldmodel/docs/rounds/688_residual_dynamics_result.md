# Round 688 residual physical-dynamics result

Round 688 passed its disjoint physical-prediction gate and is authorized for decision integration. This does not itself complete G4, so core progress remains 60%.

On 288 disjoint states and 2,304 candidate transitions, corrected ensemble predictions reduced masked structured-state MAE from 0.013213 to 0.005194, a reduction of about 61%. Candidate-utility epsilon-optimal ranking improved from 0.916667 to 0.934028. Mean regret decreased from 0.028962 to 0.018648, and maximum regret decreased from 1.762697 to 0.860003.

Every task improved on at least two of the three primary metrics. PushCube and PegInsertion improved on all three. Candidate-order error was exactly 0.0, outputs were finite, collection replay errors were exactly 0.0, and no evaluation record entered training.

The result passed all six capability gates and all 16 independent verification checks. It proves that learning a residual correction to the physical successor model is more effective than continuing to retune action-ranking losses alone.

Round 689 will now regenerate the relational ranker’s successor and predicted-utility feature groups using the corrected ensemble, retrain the same shared permutation-equivariant action-set architecture, and evaluate on new disjoint closed-loop episodes. Round 684 remains untouched.
