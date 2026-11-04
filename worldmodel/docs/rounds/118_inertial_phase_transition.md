# Round 118: Inertial Phase Transition

Date: 2026-08-09  
Result: **accepted teacher-forced authority; 8/8 gates passed**  
Evidence: `data/round-118-inertial-phase-transition.json`

Round 118 retained all Round 117 rows, folds, phase/contact features,
regularization candidates, selection order, thresholds, and transfer partitions.
It changed only the physical reference solution. For chunk duration `T`, the
baseline predicts `delta_position = current_velocity * T`, unchanged terminal
velocity, and zero contact impulse. Learning models only deviation from this
constant-velocity, no-contact solution.

All four candidates became feasible. Source selection chose ridge `10` and
absolute-consistency weight `1` by worst-depth ranking regret.

| Partition | Depth 4 physical/regret/rho | Depth 8 physical/regret/rho | Depth 10 physical/regret/rho |
|---|---|---|---|
| Source | 0.31111 / 0.09250 / 0.57688 | 0.20347 / 0.02681 / 0.85847 | 0.08818 / 0.00158 / 0.94938 |
| Held-out velocity | 0.21118 / 0.08523 / 0.76334 | 0.10328 / 0.00928 / 0.91206 | 0.03798 / 0.00017 / 0.97637 |
| Held-out friction | 0.17693 / 0.06010 / 0.78882 | 0.07967 / 0.00559 / 0.91788 | 0.05169 / 0.00071 / 0.96821 |
| Joint held-out | 0.19665 / 0.07637 / 0.77234 | 0.07745 / 0.00697 / 0.91837 | 0.05905 / 0.00015 / 0.96790 |

Every physical error is below `0.50`, every regret is below `0.15`, and every
external Spearman is above `0.40`. The strict runtime refuses leaked goals and
invalid chunk lengths, the baseline equation passes an exact numerical gate,
and a fresh process reproduces the full simulation, fitting, and metric digest.

This accepts one shared goal-independent physical transition model for
teacher-forced true states at depths 0, 4, and 8 on the prescribed planar slice.
It does not accept predicted-state recursion, controller execution, hardware
safety, or deployment.

## Next falsifiable step

Reopen only closed prediction. Starting from each true initial state, recursively
apply the accepted model to chunks 0–4, 4–8, and 8–10 with progress and valid
chunk length updated exactly. Compare cumulative physical and ranking authority
at depths 4, 8, and 10 across all four partitions. Do not train, tune, or execute
a controller. Closed control remains locked until recursive prediction passes.
