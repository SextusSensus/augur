# Round 88: Uncertainty-Aware Program Ranking

Date: 2026-08-09  
Result: **rejected (5/10 gates passed)**  
Evidence: `data/round-88-uncertainty-aware-program-ranking.json`

## Audit

Round 88 evaluates 12 fixed ten-action programs for four dimensioned terminal
goals in every factorial context: 192 context-goal groups and 2,304 candidate
rankings. The accepted anchored model predicts terminal position, velocity, and
cumulative impulse; a source-calibrated terminal uncertainty envelope controls
confidence abstention. Simulator outcomes are used only after prediction to
compute oracle rankings and regret.

No confidence threshold is feasible. The recorded threshold `0.0` is a
diagnostic fallback, not an accepted selector.

## Results at the diagnostic fallback

- source retention: `70.00%`;
- source first-choice agreement: `9.52%`;
- source normalized regret: `0.209`;
- untouched retention: `66.67%`;
- untouched first-choice agreement: `8.33%`;
- untouched normalized regret: `0.316`;
- untouched full-ranking Spearman rho: `-0.035`;
- untouched regret change versus observable fallback: `-30.15%` (worse).

Exact lineage/population, uncertainty/support enforcement, oracle isolation,
and strict reproducibility pass. Feasible selection, source authority,
untouched authority, rank correlation, and observable improvement fail.

## Scientific interpretation

Round 87's low aggregate trajectory error does not imply counterfactual ranking
accuracy. Ranking depends on small differences between programs, terminal-goal
geometry, and accumulated impulse. Those errors can reorder candidates even
when average state forecasts remain useful. Marginal state uncertainty also
produces no positive-confidence decisions under the current cost propagation.

## Decision and next step

Round 88 accepts **no offline program-ranking authority**. Round 87 remains an
accepted predictor only. No planning or action-execution claim follows.

The next experiment should learn a calibrated program-outcome or pairwise cost-
difference head from source episodes, conditioned on the causal latent and
closed-rollout summaries. It must use whole-friction validation, explicit
near-tie labels, and frozen external evaluation rather than tuning the existing
objective after seeing failures.
