# Round 91 Plan: Antisymmetric Pairwise Ranking

Date preregistered: 2026-08-09  
Status at preregistration: no Round 91 pair fitted

## Objective

Learn the signs and margins of goal-conditioned program cost differences
directly, while preserving the physical world model as the source of predicted
outcomes and interaction histories.

## Program score and antisymmetry

Build one feature vector per program and goal from Round 90 corrected and raw
physical outcomes, their unchanged dimensioned costs, causal latent, exact
10x7 action order, ten impulse/contact predictions, and goal-by-outcome
interactions. A linear score `s(program, goal)` induces pair difference
`s(a,g)-s(b,g)`. The runtime must prove exact sign reversal when pair order is
swapped and zero self-difference.

## Pair population

For each source context and four goals, form all 66 unordered pairs among 12
programs. Normalize oracle cost differences by the greater of each group's cost
range and a source 10th-percentile positive range floor. Calibrate a near-tie
margin from the source 10th percentile of positive pair magnitudes, capped at
0.05, and exclude those pairs from fitting while retaining them for tie-aware
evaluation.

Select ridge from five candidates by complete-friction held ranking regret,
then pair RMSE. The observable ablation removes the causal latent. External
targets are sealed until ridge, range floor, tie margin, residual uncertainty,
and confidence threshold freeze.

## Ranking and gates

Rank supported programs by their scalar scores. Confidence is the best/second
score margin divided by source 90th-percentile absolute pair residual. Select
threshold from `0, .25, .5, 1` under the same source retention/agreement/regret
constraints as Round 90.

Require exact lineage; exact 7,920 source pairs before tie exclusion; strict
antisymmetry; whole-friction source selection; source and untouched retention
at least 25%, tie-aware agreement at least 45%, regret at most 0.15; untouched
Spearman at least 0.40; at least 20% regret improvement over Round 90; at least
10% pair-error degradation without latent; oracle isolation; finite scores;
refusals, deterministic repeat, child reproduction, and unchanged upstream.

## Boundary

Passing establishes offline ranking for fixed simulated programs and goals. It
does not authorize online planning, action execution, policy, hardware safety,
or deployment.
