# Round 90 Plan: Ordered Factorized Program Outcome

Date preregistered: 2026-08-09  
Status at preregistration: no Round 90 fit or ranking evaluated

## Hypothesis

Round 89 discarded exact action order and forced terminal state and accumulated
impulse through one head. Retaining the full ordered program and predicted
interaction history should improve mechanism-aware terminal outcomes and
counterfactual ordering.

## Representation and heads

Each episode input contains frozen closed-rollout terminal outcome, initial
observable geometry/velocity, exact 10x7 one-hot actions, ten predicted normal
impulses, ten predicted contact probabilities, and the 16-coordinate causal
episode latent. Friction, context, role, goals, realized outcomes, and oracle
costs remain forbidden.

Use two standardized ridge heads: four terminal displacement/velocity outputs
and one nonnegative cumulative-impulse output. The conditioned model includes
latent interactions with predicted terminal and summarized interaction trace;
the observable ablation removes latent coordinates and interactions. Enumerate
all 25 state/impulse ridge pairs with complete-friction source validation and
rank by worst then mean normalized physical-outcome error.

## Robust ranking calibration

Recompute the unchanged four Round 88 objectives from corrected outcomes. Set a
normalization floor to the source 10th percentile of positive oracle cost
ranges. Normalize every group by the greater of its own range and that floor.
Calibrate the near-tie margin from the source 10th percentile of positive
best/second gaps, capped at 0.05, and cost uncertainty from the source 90th
percentile corrected-cost error.

Remove unsupported candidates individually and require two remaining programs.
Select confidence threshold from `0, .25, .5, 1` using source-only retention,
tie-aware agreement, regret, and complete-friction feasibility exactly as in
Round 89.

## Gates

Require exact immutable lineage and 576 samples; exact ordered-action and
interaction schemas; all 25 complete-friction candidates and no external
selection reads; source and untouched retention at least 25%, agreement at
least 45%, regret at most 0.15; untouched Spearman at least 0.40; at least 20%
untouched regret improvement over Round 89; at least 10% outcome degradation
without latent; finite nonnegative outputs; strict refusals, deterministic
repeat, child-process reproduction, and unchanged upstream bytes.

## Boundary

Passing establishes offline ranking for the fixed simulated programs and goals.
It does not authorize online planning, execution, policy, hardware safety, or
deployment.
