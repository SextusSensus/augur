# Round 93: Dimensioned Mechanism Bottleneck

Date: 2026-08-09  
Result: **rejected (12/13 gates passed)**  
Evidence: `data/round-93-dimensioned-mechanism-bottleneck.json`  
Evidence SHA-256: `60814378162ac08aa1257cae4f8f158d16e8daf13c42ac2ed0b9a49e6c90d3fb`

## Model

Round 93 uses six nonconstant, named median coordinates from the causal probe:
signed speed decay, action tracking, path efficiency, velocity change per
impulse, impulse per action speed, and lateral response. All eight excluded IQR
channels are exactly zero for the one-transition probe. The score includes
mechanism/action and mechanism/goal/action interactions while excluding
outcomes, costs, traces, friction labels, and context identity.

Whole-friction source selection chooses ridge `0.01` and confidence threshold
`0`. The frozen population and 3,683 non-tie source pairs are unchanged.

## Results

- source retention, agreement, and regret: `100%`, `76.67%`, `0.11825`;
- untouched retention, agreement, and regret: `100%`, `83.33%`, `0.08695`;
- untouched Spearman rho: `0.6071`;
- observable source and untouched regret: `0.19151` and `0.18462`;
- causal-latent regret improvement: `61.96%` source and `112.33%` untouched;
- conditioned and observable held-source pair RMSE: `0.55639` and `0.61092`;
- pair-error ablation degradation: `9.801%`, versus the required `10%`;
- removing goal-conditioned mechanism interactions worsens pair RMSE by
  `2.725%`, passing the `2%` gate.

Twelve gates pass. The sole failure is causal pair-error dependence, short by
`0.199` percentage points. Reproducibility, lineage, schema, invariance,
antisymmetry, source feasibility, and untouched ranking gates pass.

## Decision and next step

Round 93 accepts **no dimensioned mechanism ranking authority**. The miss is
narrow, but post-audit threshold relaxation would invalidate the Gauntlet. The
next experiment may preregister authority-constrained hyperparameter selection:
discard source candidates that fail every scientific source gate, then rank
feasible candidates by regret. The untouched role must remain sealed. Online
planning and execution remain unauthorized.
