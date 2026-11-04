# Round 120: Closed Residual-Gain Calibration

Date: 2026-08-09  
Result: **accepted; 8/8 gates passed**  
Evidence: `data/round-120-closed-residual-gain.json`

Round 120 kept the exact inertial baseline, Round 118 learned transition,
4,608 trajectories, recursive state update, partitions, metrics, and authority
thresholds fixed. It varied only one scalar multiplying the learned correction.
All five gains were scored on source trajectories; external partitions remained
sealed until gain `0.75` was selected by the preregistered rule.

| Partition | Depth 4 physical/regret/rho | Depth 8 physical/regret/rho | Depth 10 physical/regret/rho |
|---|---|---|---|
| Source | 0.23586 / 0.09745 / 0.69136 | 0.29739 / 0.09434 / 0.63192 | 0.34911 / 0.09653 / 0.53491 |
| Held-out friction | 0.20325 / 0.06223 / 0.74628 | 0.24461 / 0.08040 / 0.65508 | 0.31235 / 0.09547 / 0.51648 |
| Held-out velocity | 0.24899 / 0.10725 / 0.68246 | 0.32411 / 0.12089 / 0.63453 | 0.38894 / 0.12399 / 0.54726 |
| Joint held-out | 0.21847 / 0.08019 / 0.74830 | 0.27845 / 0.10510 / 0.64836 | 0.36877 / 0.12164 / 0.52064 |

Gains `0.75` and `1.0` were source-feasible. Gain `0.75` minimized worst-depth
source regret (`0.09745`) and restored the failed held-out-friction depth-10
Spearman from Round 119's `0.39532` to `0.51648`. Every partition and depth is
below physical error `0.50` and regret `0.15`, and above Spearman `0.40`.

This accepts calibrated closed prediction and analytic program-ranking authority
only for the isolated planar simulator, fixed ten-action programs, prescribed
structured states, and tested transfer partitions. It does not establish
controller execution, online adaptation, image or video understanding, robot
hardware safety, or deployment authority.

The next round should freeze this checkpoint and test it inside full-horizon
receding-horizon control. Controller selection must use source episodes only;
realized performance must be compared with the local dynamic, stationary,
fixed-program, and idle baselines before the external partitions are opened.
