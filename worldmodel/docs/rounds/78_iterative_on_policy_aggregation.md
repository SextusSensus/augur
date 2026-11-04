# Round 78: Iterative On-Policy Aggregation

Date: 2026-08-09  
Result: **rejected (6/10 gates passed)**  
Evidence: `data/round-78-iterative-on-policy-aggregation.json`

## Iteration trace

Round 78 begins from Round 75 and runs three 10% generated-state updates. Each
iteration regenerates all 1,995 source inputs from the current accepted model.
All three updates pass source teacher preservation and improve the closed-source
worst ratio, so none is rolled back.

| Iteration | Worst ratio before | After | Relative improvement | Max source teacher RMSE degradation |
|---:|---:|---:|---:|---:|
| 1 | 1.5148 | 1.2202 | 19.44% | 0.36% |
| 2 | 1.2202 | 1.0556 | 13.50% | -0.09% |
| 3 | 1.0556 | 1.0115 | 4.18% | -0.17% |

The trace proves that current-policy regeneration works and is not stale.

## Final closed-rollout results

| Quantity | Calibration improvement by depth 0/1/2 | Unseen improvement by depth 0/1/2 | Gate |
|---|---|---|---|
| Position | 72.33% / 43.15% / -1.15% | 69.34% / 43.26% / -18.72% | fail |
| Velocity | 50.69% / 38.96% / 30.00% | 49.64% / 39.31% / 6.31% | fail |
| Impulse | 51.82% / 42.05% / 31.27% | 61.24% / 36.71% / 26.26% | pass |
| Contact balanced accuracy | 100% / 91.52% / 87.89% | 100% / 87.70% / 85.02% | pass individually |

Maximum state-error growth falls from Round 77's `4.31x` to `2.94x`, still
above `2.50x`. Calibration planning first-action agreement is 46.67%; unseen is
61.11%. Normalized regret remains low in both roles.

## Preservation failure

Source teacher metrics remain preserved, but unseen teacher-forced position
does not: depth-2 position improvement becomes -18.06%, producing maximum
unseen teacher RMSE degradation of 158.47% relative to Round 75. The final
teacher preservation gate therefore fails even though source validation passes.

## Scientific interpretation

Iterative on-policy aggregation directly repairs much of the source recursive
error, validating the mechanism. Its source acceptance criterion nevertheless
overfits the five calibration contexts. Continued source improvement selects
updates that do not preserve the unseen physical condition. The missing element
is mechanism-robust source validation, not more iterations or external tuning.

## Claim boundary

No closed recursive or learned planning authority is accepted. Round 75 remains
the promoted teacher-forced checkpoint. The Round 78 checkpoint is diagnostic
only; no policy, hardware, safety, broad robotics, or deployment claim follows.

## Identities

- checkpoint file SHA-256: `a4fd4c18c75cc60aaf41c3c2f2e249c5eca3beb85b8e835dffa7c86a6b4f717c`;
- core SHA-256: `4978c4befde9657daff3c22a1a50a08858f8b99f6c740211c82a906333f7e353`;
- evidence SHA-256: `e6779c0100d4d504f9bd1b6292e36a33c25d9af0ef93f930ab1201539981c4d3`.

## Next falsifiable step

Preregister leave-one-source-context-out on-policy validation. Select update
count and rollback from worst held-source-context teacher and closed metrics,
then refit the frozen choice on all source contexts before one untouched unseen
audit.
