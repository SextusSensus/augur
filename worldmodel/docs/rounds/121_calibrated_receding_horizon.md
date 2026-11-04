# Round 121: Calibrated Full-Horizon Receding Control

Date: 2026-08-09  
Result: **rejected; 9/10 gates passed**  
Evidence: `data/round-121-calibrated-receding-horizon.json`

Round 121 froze the accepted gain-`0.75` predictor, ranked complete ten-action
programs at every observation, selected prefix `2` from source contexts only,
and executed 7,680 policy episodes across source and three sealed transfer
partitions. All actions were independently supervised and the full computation
reproduced in a fresh process.

| Partition | Calibrated | Local | Stationary | Old fixed | Idle |
|---|---:|---:|---:|---:|---:|
| Source | 0.30385 | 0.41311 | 0.41767 | 0.60246 | 0.65188 |
| Held-out friction | 0.27776 | 0.34826 | 0.34352 | 0.26752 | 0.65267 |
| Held-out velocity | 0.28960 | 0.40381 | 0.43658 | 0.51404 | 0.64985 |
| Joint held-out | 0.28533 | 0.34600 | 0.35400 | 0.24090 | 0.64983 |

The calibrated controller beats local, stationary, and idle on every partition
and beats the old fixed policy on source and held-out velocity. It loses to old
fixed by `3.83%` on held-out friction and `18.44%` on joint transfer, so the
external-improvement gate fails. No realized controller authority is accepted.

This is not a reason to relax the threshold. The next audit must determine why
the old fixed predictor-policy combination improves abruptly under held-out
friction while calibrated controller cost remains comparatively stable.
