# Round 92 Plan: Causal Intervention Ranking

Date preregistered: 2026-08-09  
Status: no Round 92 model fit or external ranking evaluated

## Falsifiable claim

A causal probe latent, interacting with an ordered action program, improves
program ranking when physical mechanism changes alter the optimal action under
matched geometry and goals. A context-constant additive latent is forbidden
because it cancels from within-context pair differences.

## Frozen population and isolation

Reuse the 48 factorial contexts, four goals, and twelve ten-step programs from
Rounds 81 and 88-91. This gives 192 ranking groups and exactly 7,920 unordered
source pairs before near-tie exclusion. Source friction values are used for all
model and threshold selection. The interpolation-friction role remains sealed
until all choices are frozen.

The decision payload contains only the exact 10x7 ordered action tensor, the
two-dimensional terminal goal, and the 16-dimensional causal probe latent.
Predicted and oracle outcomes, costs, interaction traces, context identifiers,
friction labels, and simulator metadata are excluded. Thus observable-only
features are exactly invariant for a given program and goal across matched
mechanism interventions.

## Model

The observable score uses exact ordered actions plus source-fixed action-count,
time-moment, and goal/action interaction features. The conditioned score adds
bilinear products between the causal latent and the 14-dimensional action
descriptor. Pair differences remain exactly `s(a,g)-s(b,g)`, enforcing
antisymmetry and zero self-difference.

Select ridge from `0.01, 0.1, 1, 10, 100` by worst whole-friction source regret,
then mean regret and pair RMSE. Near-tie margin and cost-range floor are inherited
exactly from the source-only Round 91 calibration. Select confidence from
`0, 0.25, 0.5, 1` using source data only.

## Gates frozen before execution

- exact lineage, 192 groups, 7,920 pre-exclusion source pairs, and no external
  selection reads;
- observable feature equality across matched mechanism interventions;
- optimal program varies with friction in at least 75% of matched source and
  50% of matched untouched geometry-goal sets;
- exact antisymmetry and zero self-difference;
- source and untouched retention at least 25%, agreement at least 45%, regret
  at most 0.15, and untouched Spearman rho at least 0.40;
- removing the causal latent worsens held-source pair RMSE by at least 10%,
  source retained regret by at least 10%, and untouched retained regret by at
  least 10%;
- strict malformed-input refusal, finite output, immutable upstream artifacts,
  oracle isolation, and independent-process reproducibility.

Passing authorizes only offline causal-latent-dependent ranking of fixed
simulated programs. It does not authorize online planning, policy learning,
actuation, hardware probes, safety, or deployment.
