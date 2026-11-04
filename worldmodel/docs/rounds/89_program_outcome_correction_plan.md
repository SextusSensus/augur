# Round 89 Plan: Program-Outcome Correction

Date preregistered: 2026-08-09  
Status at preregistration: no Round 89 model fitted

## Hypothesis

Round 88 failed because small program-specific terminal and impulse errors
reordered costs. Learn a goal-independent terminal physical-outcome correction,
then recompute every unchanged Round 88 objective from corrected outcomes.

## Inputs and targets

For each Round 86 episode, derive inference inputs from the frozen Round 87
closed rollout: predicted terminal displacement/velocity/cumulative impulse,
initial observable geometry and velocity, causal episode latent, and a fixed
program descriptor (seven action frequencies, cumulative action vector, total
action norm, and switch fraction). Targets are recorded terminal displacement,
terminal velocity, and cumulative impulse. Friction, context, role, goal, and
oracle cost are forbidden model inputs.

The conditioned ridge model adds bounded latent-by-predicted-outcome
interactions. An otherwise identical observable model omits latent coordinates.
Select ridge using five complete-friction source folds, ranked by worst then
mean normalized physical-outcome RMSE. Fit the frozen winner on all source
episodes before one untouched audit.

## Ranking, ties, and abstention

Apply the unchanged Round 88 goals and terminal objective to corrected physical
outcomes. Calibrate a near-tie margin as the source 10th percentile of positive
best-to-second normalized oracle gaps, capped at 0.05. A choice counts as
tie-aware correct when normalized oracle regret is within that margin.

Unsupported candidates are individually removed; a group needs at least two
supported programs. Calibrate a source 90th-percentile normalized cost error.
Ranking confidence is predicted best-to-second normalized margin divided by
twice that error. Enumerate confidence thresholds `0, .25, .5, 1` on source
only; require at least 25% retention, 45% tie-aware agreement, and regret at
most 0.15. Rank feasible thresholds by worst-friction regret, mean regret,
retention, then confidence.

## Gates

Require exact immutable lineage and 576 outcome samples; strict inference
schema; complete-friction source validation with no external selection reads;
source and untouched retention/agreement/regret thresholds; untouched Spearman
at least 0.40; at least 20% untouched regret improvement over direct Round 88
costs; at least 10% error degradation without the causal latent; finite
nonnegative physical outputs; refusals, deterministic repeat, child-process
reproduction, and unchanged upstream bytes.

## Boundary

Passing establishes offline fixed-program outcome correction and ranking on
simulation. It does not authorize online planning, action execution, policy,
hardware safety, or deployment.
