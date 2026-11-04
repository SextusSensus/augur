# Round 113: Explicit Dynamic-State Transfer

Date: 2026-08-09  
Result: **accepted for the bounded dynamic-state slice; 12/12 gates passed**  
Evidence: `data/round-113-dynamic-state-transfer.json`

Round 113 introduced a separate simulator adapter that applies a prescribed
object velocity at body creation and acknowledges both that velocity and zero
prebranch physics substeps. The historical simulator was not modified. All
4,608 task branches were independently reset, acknowledged, and crossed over
four velocities, twelve geometries, eight friction mechanisms, and twelve action
programs.

The Round 112 representation and hyperparameters were frozen: contact-time
features, ridge `100`, absolute weight `0.1`, and residual gain `0.5`. The model
was refit using only three source velocity regimes and five source frictions.
The orthogonal velocity `(0,0.06)` m/s and three interpolation frictions were
never used for selection.

| Partition | Rows | Physical error | Ranking regret | Spearman |
|---|---:|---:|---:|---:|
| Source friction + source velocity | 2,160 | 0.30051 | 0.13374 | 0.56324 |
| Source friction + held-out velocity | 720 | 0.22196 | 0.08398 | 0.70769 |
| Held-out friction + source velocity | 1,296 | 0.19858 | 0.08172 | 0.70055 |
| Held-out friction + held-out velocity | 432 | 0.19763 | 0.07403 | 0.70770 |

The source full/no-state/no-mechanism pair RMSE was
`0.21885/0.24748/0.24850`. Removing state degraded error by `13.08%`; removing
mechanism degraded it by `13.55%`. Exact state identity, strict runtime
refusals, forbidden-field isolation, immutable lineage, and fresh-process
reproducibility all passed.

This accepts physical prediction and analytic candidate-ranking transfer across
the four prescribed moving states in the isolated planar simulator. It does not
establish broad velocity support, recursive prediction, realized closed-loop
advantage, hardware safety, or deployment authority.

## Next falsifiable step

Use the accepted dynamic-state checkpoint inside safety-supervised receding-
horizon execution. Reobserve state after every action, rank only physical-model
predictions using an external dimensioned objective, and compare realized cost
against fixed-program, stationary-model, and idle baselines. Keep the held-out
velocity/friction intersection untouched until final evaluation.
