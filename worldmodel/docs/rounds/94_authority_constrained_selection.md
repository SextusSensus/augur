# Round 94: Authority-Constrained Selection

Date: 2026-08-09  
Result: **accepted (14/14 gates passed)**  
Evidence: `data/round-94-authority-constrained-selection.json`  
Evidence SHA-256: `1fdb44eb8be9eae243f56d1fed71b04c1f8d71aef7dc650d3f12d4423299dd20`

## Selection protocol

Round 94 changes no model feature, physical coordinate, split, margin, or
authority threshold from Round 93. It changes only source-selection order. Each
ridge candidate must first pass source causal pair-error dependence,
goal-conditioned mechanism dependence, retention, agreement, regret, and
complete-friction coverage. Performance ordering is applied only afterward.
An empty feasible set causes rejection.

Exactly one of five candidates is feasible. Ridge `0.1` passes with 10.60%
pair-error ablation degradation and 2.093% goal-interaction improvement. Ridge
`0.01`, previously selected by regret, is excluded at 9.801% pair dependence.
Confidence threshold `0` is then selected from source data. The untouched role
has zero selection reads.

## Results

- source retention, agreement, and normalized regret: `100%`, `75%`, `0.11951`;
- untouched retention, agreement, and regret: `100%`, `84.72%`, `0.07321`;
- untouched Spearman rho: `0.5946`;
- conditioned versus observable held-source pair RMSE: `0.55238` versus
  `0.61092`, giving `10.60%` causal pair-error dependence;
- observable source and untouched regret: `0.19151` and `0.18462`;
- physical-bottleneck regret improvement: `60.25%` source and `152.17%`
  untouched;
- goal/mechanism/action pair-error contribution: `2.093%`;
- exact observable intervention invariance, antisymmetry, self-zero,
  immutable lineage, strict refusals, and child-process reproduction all pass.

## Accepted claim

Round 94 accepts **offline dimensioned causal-mechanism fixed-program ranking
authority** on the frozen simulated matched-intervention benchmark. Given the
exact ordered program, goal, and six-coordinate causal probe fingerprint, the
artifact may rank the twelve in-contract candidates or abstain according to its
frozen support and confidence contract.

This is not a planner or controller. It has not generated candidate actions,
replanned after observations, executed its choice, handled disturbances,
validated probe safety on hardware, or transferred to a robot. The next
experiment must audit receding-horizon simulated decision and execution with a
separate safety supervisor and realized-outcome comparison. Hardware remains
unauthorized.
