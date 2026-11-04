# Round 90: Ordered Factorized Program Outcome

Date: 2026-08-09  
Result: **rejected (6/10 gates passed)**  
Evidence: `data/round-90-ordered-factorized-program-outcome.json`

## Model

Round 90 replaces aggregate program features with the exact 10x7 ordered action
tensor and ten-step predicted impulse/contact trace. Separate ridge heads predict
terminal displacement/velocity and cumulative impulse. Twenty-five ridge pairs
are evaluated by complete-friction source folds. State ridge `10` and impulse
ridge `0.1` win. A source-derived cost-range floor prevents near-static goals
from producing singular normalized confidence.

## Results

- source tie-aware agreement: `68.33%`;
- source normalized regret: `0.153` (just above `0.15`);
- untouched tie-aware agreement: `65.28%`;
- untouched normalized regret: `0.206` (above `0.15`);
- untouched Spearman rho: `0.385` (below `0.40`);
- untouched regret improvement over Round 89: `10.88%` (below `20%`);
- causal latent dependence passes.

No confidence threshold is feasible because zero-threshold source regret misses
the bar; positive thresholds retain no groups. Exact ordered schema, lineage,
factorized source selection, causal latent dependence, oracle isolation, and
reproducibility pass.

## Interpretation

Temporal program order and interaction factorization improve every principal
ranking metric and restore meaningful latent dependence. They do not close the
decision gap. Regressing absolute physical outcomes optimizes average outcome
error rather than the signs and margins of pairwise goal-conditioned cost
differences that determine rankings.

## Decision and next step

Round 90 accepts **no ordered-program ranking authority**. The next experiment
should train a goal-conditioned pairwise cost-difference model on source program
pairs, exclude or label calibrated near ties, enforce antisymmetry, validate by
complete friction, and reconstruct rankings from pairwise scores before one
untouched audit.
