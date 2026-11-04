# Round 91: Antisymmetric Pairwise Program Ranking

Date: 2026-08-09  
Result: **rejected (9/10 gates passed)**  
Evidence: `data/round-91-antisymmetric-pairwise-ranking.json`  
Evidence SHA-256: `81d73bb4f8d09efed79292bd4a1d0f02c091a6a2a6a6f97efde790f2ecb8e41c`

## Model and protocol

Round 91 freezes the Round 90 physical-outcome model and learns a linear,
goal-conditioned scalar score for each ordered program. Pairwise differences
are `s(a, g) - s(b, g)`, guaranteeing exact antisymmetry and zero
self-difference. Training uses only source roles, removes source-calibrated near
ties, selects ridge regularization by five whole-friction folds, and opens the
untouched role only after the model and confidence threshold are frozen.

The source population contains exactly 7,920 unordered pairs before tie
exclusion and 3,683 afterward. The selected ridge is `10`, the normalized
near-tie margin is `0.01471`, the cost-range floor is `0.04618`, and the
confidence threshold is `0.25`.

## Results

- source retention: `30.00%`;
- source tie-aware agreement: `83.33%`;
- source normalized regret: `0.01369`;
- untouched retention: `30.56%`;
- untouched tie-aware agreement: `100.00%`;
- untouched normalized regret: `0.000436`;
- untouched Spearman rho: `0.4865`;
- regret improvement over Round 90: `99.79%`;
- antisymmetry and self-difference maximum errors: exactly `0`;
- conditioned and observable-only pair RMSE: both `0.5459714`;
- latent-ablation degradation: approximately `0%`, below the required `10%`.

Nine gates pass, including population, lineage, whole-friction selection,
source feasibility, untouched ranking, regret improvement, algebraic
invariants, strict refusal checks, and independent-process reproducibility.
Only causal latent dependence fails.

## Interpretation and decision

Direct pairwise supervision fixes the decision-objective mismatch seen in
Rounds 88-90. However, the result does not demonstrate that physical-system
identification caused the ranking quality: removing the episode latent leaves
pairwise error unchanged. The ranker may be exploiting other correlations in
this narrow simulated population.

Round 91 therefore accepts **no pairwise program-ranking authority**. The strong
untouched result is diagnostic evidence, not deployment evidence. The next
experiment must create interventions for which overlapping observable programs
have different optimal rankings under different identified dynamics, then
require the causal latent to improve pairwise error and decision regret. Online
replanning and hardware execution remain unauthorized.
