# Round 119: Closed Inertial Prediction

Date: 2026-08-09  
Result: **rejected; 9/10 gates passed**  
Evidence: `data/round-119-closed-inertial-prediction.json`

Round 119 froze the accepted Round 118 checkpoint and performed no training,
selection, calibration, or controller execution. It recursively propagated
predicted displacement, velocity, relative geometry, progress, chunk length, and
impulse across depths 4, 8, and 10 for all 4,608 trajectories. Initialization,
lineage, exact depth-4 identity, finite nonnegative boundaries, goal/oracle
isolation, refusals, and fresh-process reproducibility passed.

| Partition | Depth 4 physical/regret/rho | Depth 8 physical/regret/rho | Depth 10 physical/regret/rho |
|---|---|---|---|
| Source | 0.19368 / 0.06014 / 0.78353 | 0.31795 / 0.08321 / 0.57953 | 0.42598 / 0.10215 / 0.44786 |
| Held-out velocity | 0.21118 / 0.08523 / 0.76334 | 0.33685 / 0.11187 / 0.59435 | 0.46460 / 0.13761 / 0.47794 |
| Held-out friction | 0.17693 / 0.06010 / 0.78882 | 0.29307 / 0.07227 / 0.54983 | 0.40466 / 0.09305 / **0.39532** |
| Joint held-out | 0.19665 / 0.07637 / 0.77234 | 0.31873 / 0.10917 / 0.56158 | 0.45027 / 0.13020 / 0.44003 |

Every source gate passes. Every physical error is below `0.50`, every regret is
below `0.15`, and eleven of twelve transfer depth cells pass all authorities.
Only held-out-friction depth-10 Spearman misses `0.40`, by `0.00468`. The result
remains rejected; proximity does not change the preregistered threshold.

No closed prediction authority is accepted. Round 120 may test whether repeated
learned-correction amplitude is miscalibrated relative to the exact inertial
baseline. A small scalar gain grid must be selected from closed source outcomes
only, applied uniformly at every phase and partition, and evaluated once on the
sealed transfer populations. No threshold or representation may change.
