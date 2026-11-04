# Round 79 Held-Context On-Policy Selection Plan

Date preregistered: 2026-08-09  
Status: **preregistered before fold training or external inspection**

## Hypothesis

Worst-fold validation across source physical contexts can prevent the external
overfitting observed when Round 78 selected iteration count on refit contexts.

## Frozen folds

Use the five calibration contexts as leave-one-context-out folds. For each fold:

1. fit a teacher-only initial model on four contexts using the exact Round 73
   head identities, router, targets, and Round 75 velocity scale vector;
2. evaluate iteration 0 teacher and closed rollout on the untouched fifth
   context;
3. run exactly three 10% on-policy updates on the four fit contexts, regenerating
   their current-policy states before every update;
4. evaluate each iteration 1-3 on the held context without using its outcomes
   for fitting, stopping, rollback, or within-fold updates.

The held context is read only for the cross-fold iteration-count selector. No
external interpolation context is read anywhere in folds.

## Frozen global selection

For each iteration count `k in {0,1,2,3}`, require every held fold to preserve
its iteration-0 teacher RMSE within 5%, contact accuracy within 0.02, and the
unchanged teacher authority thresholds. Feasible counts are ranked by:

1. worst held-fold closed position/velocity/impulse RMSE ratio;
2. mean held-fold closed ratio;
3. smaller iteration count.

Iteration 0 is the explicit rollback option. After selecting `k`, start from
the exact Round 75 checkpoint and replay exactly `k` 10% on-policy updates on
all five source contexts. Only then read the external contexts once.

## Frozen gates

1. exact Round 67/68/73/75-78 lineage, five folds, identities, update, heads,
   targets, scales, router, split, schema, and units;
2. each fold has four fit and one held context, zero held fitting rows, exactly
   1,596 regenerated inputs per update, and no external reads;
3. all four iteration counts are evaluated in every fold and the global choice
   exactly matches feasibility/ranking;
4. all-source replay uses exactly the chosen count with 1,995 regenerated rows
   per update and final teacher source/unseen preservation passes;
5-9. unchanged Round 76 support, closed position, velocity, impulse,
   contact/error-growth, and planning agreement/regret gates;
10. fold leakage, missing fold/count, stale generation, changed update/head/
    target/scale, external selection, metadata, nonfinite input, incomplete
    output, and unsupported continuation refuse; folds, replay, final audit, and
    identities reproduce in a child process while upstream remains unchanged.

## Claim boundary

Passing accepts closed three-transition rollout and simulated planning-
evaluation authority only on this frozen benchmark. It does not accept policy
execution, hardware, safety, broad robotics, or deployment.

## Planned artifacts

- `configs/round79_held_context_on_policy_selection.json`;
- `checkpoints/round-79-held-context-selected-model-v0_1.json`;
- `experiments/79_held_context_on_policy_selection_harness.py`;
- `data/round-79-held-context-on-policy-selection.json`;
- `docs/rounds/79_held_context_on_policy_selection.md`.
