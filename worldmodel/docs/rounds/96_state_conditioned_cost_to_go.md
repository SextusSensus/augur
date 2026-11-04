# Round 96: State-Conditioned Cost-to-Go

Date: 2026-08-09  
Result: **rejected (7/10 gates passed)**  
Evidence: `data/round-96-state-conditioned-cost-to-go.json`  
Evidence SHA-256: `75c65e1195f6a580c3924f6cf3daa720add28dbe5bbe1669ce353bd955a29f34`

## Dataset and model

Round 96 constructs 14,400 source fixed-program rows, 600 source controller-
induced rows, and 8,640 sealed fixed-program rows spanning every decision depth
from zero through nine. Each target is realized future dimensioned cost from the
current observed state. The model consumes relative robot-object geometry,
object velocity, remaining goal, progress, exact remaining actions, and six
causal mechanism coordinates, and predicts `log(1 + cost-to-go)`.

Ridge `100` is selected using five whole-friction source folds for the full,
no-current-state, and no-mechanism families under identical tuning.

## Results

- source normalized RMSE: `0.6314`, above the `0.50` gate;
- untouched normalized RMSE: `0.5092`, narrowly above `0.50`;
- current-state ablation degradation: `11.97%`, passing `10%`;
- causal-mechanism ablation degradation: `39.06%`, passing `10%`;
- source depth-zero regret and Spearman: `0.2088` and `0.2077`;
- untouched depth-zero regret and Spearman: `0.2370` and `0.2266`.

Population, isolation, whole-friction selection, both causal feature ablations,
oracle isolation, strict refusals, finite inference, immutable lineage, and
independent reproduction pass. Source prediction, untouched prediction, and
depth-zero ranking preservation fail.

## Interpretation and next step

Round 96 verifies that current state and identified dynamics are necessary, but
direct scalar cost regression entangles goal geometry, terminal state, velocity,
and impulse. It fits average return without preserving the pairwise differences
needed for action choice, especially when holding out low friction.

No state-conditioned cost-to-go authority is accepted. The next model should be
goal-independent and factorized: predict remaining terminal displacement,
terminal velocity, and future cumulative impulse from current state, mechanism,
and program; then compute cost with the exact dimensioned objective. It must
retain whole-friction folds, on-policy source rows, state/mechanism ablations,
and one untouched audit. Closed-loop and hardware authority remain absent.
