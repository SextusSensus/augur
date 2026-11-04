# Round 741: distributional tail-regret training progress

Round 741 collected 64 fresh fit episodes, 512 decision states, and 4,096 exact
counterfactual transitions. Corpus verification passed 12/12 with zero reset,
restore, and branch errors.

The frozen parent produced 455 epsilon-tail candidate labels and 388 catastrophic
candidate labels across 186 and 179 states respectively. Distributional tensorization
passed 15/15 checks with no label leakage into inputs.

Three 265,348-parameter models completed 10,000 optimizer steps each. They predict
expected utility, median regret, 90th-percentile regret, and catastrophic-regret
probability. Independent training verification passed 16/16, including quantile
ordering, candidate permutation equivariance, distinct terminal checkpoints, exact
fit lineage, and zero retries. Evidence:
`3ff7c52203cddb1fc6cfd07822920504bccc3d4066eea2eaed550bed2e432963`.

Fresh evaluation collection is now authorized. No selection, calibration, outer, or
protected outcome was opened during training.

Verified progress remains **60%** until the distributional decision rule passes fresh
calibration and closed-loop gates.
