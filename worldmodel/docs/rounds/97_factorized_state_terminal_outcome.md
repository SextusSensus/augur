# Round 97: Factorized State-Conditioned Terminal Outcome

Date: 2026-08-09  
Result: **rejected (8/10 gates passed)**  
Evidence: `data/round-97-factorized-state-terminal-outcome.json`  
Evidence SHA-256: `e7e605415fc5b607075cb1b924f72c45d94a02213079c268780fd9b10dbb75f5`

## Model and data

Round 97 removes the goal from learned inference and predicts terminal
displacement, terminal velocity, and future cumulative impulse. It uses 3,600
source fixed-program rows, 600 source controller-induced rows, and 2,160 sealed
fixed-program rows across depths zero through nine. Goal costs are reconstructed
afterward with the exact dimensioned objective.

Ridge `10` is selected for the full and no-state models; ridge `100` is selected
for the no-mechanism model under identical whole-friction validation.

## Results

- source/untouched aggregate physical error: `0.1629`/`0.09658`;
- source coordinate RMSE for displacement x/y, velocity x/y, and impulse:
  `0.1291`, `0.03079`, `0.02965`, `0.01304`, `0.13208`;
- untouched coordinate RMSE: `0.06387`, `0.02329`, `0.02463`, `0.01004`,
  `0.09962`;
- mechanism-ablation degradation: `32.04%`, passing;
- current-state-ablation degradation: `4.06%`, below `10%`;
- source analytic ranking regret: `0.1459`, passing `0.15`;
- untouched regret and Spearman rho: `0.2060` and `0.3238`, failing.

Physical prediction, population, selection, mechanism dependence, isolation,
refusals, finite inference, and independent reproduction pass. Current-state
dependence and analytic ranking authority fail.

## Interpretation and next step

Goal-independent factorization repairs aggregate prediction and source ranking.
Current state remains underidentified because fixed trajectories couple state,
depth, and remaining action history; the program descriptor can partly stand in
for state. The small on-policy addition does not break that correlation.

No factorized terminal-outcome authority is accepted. Round 98 should replay to
identical observed states, branch multiple candidate programs, and record their
physical outcomes. Whole-state groups must remain intact across folds. Closed-
loop and hardware authority remain absent.
