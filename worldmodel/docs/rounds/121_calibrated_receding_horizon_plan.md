# Round 121 Plan: Calibrated Full-Horizon Receding Control

Date preregistered: 2026-08-09  
Status: **frozen before controller execution**

## Question

Does the accepted Round 120 closed predictor improve realized ten-action
control when complete candidate programs are rescored after new observations?

## Frozen intervention

Load the accepted gain-`0.75` checkpoint without fitting. At each replan, use
the current structured relative pose, object velocity, and identified mechanism
latent to predict every complete ten-action candidate through the accepted
4/8/10 closed rollout. Apply the goal-dependent cost outside the physical model,
execute only prefix `1`, `2`, or `4` through the independent supervisor, then
reobserve. Full ten-action prediction at every replan preserves the validated
phase representation; no unsupported short-chunk inference is introduced.

## Selection and sealed evaluation

Select the prefix only on the 45 frozen source-selection contexts and four
goals. A candidate is feasible only if it improves over the frozen Round 114
local, stationary, fixed-program, and idle policies by `1%`, `1%`, `3%`, and
`10%`, respectively, with every dispatch supervised. Select the feasible
candidate with lowest mean cost, breaking ties by shorter prefix.

After selection, evaluate source, held-out-friction, held-out-velocity, and
joint-held-out populations once. Each external partition must independently
meet the same four improvement thresholds. No external outcome may affect
selection, thresholds, model parameters, candidate programs, goals, or safety
limits.

## Gates

1. exact immutable Round 120 and Round 114 lineage;
2. exact accepted gain and full 4/8/10 horizon use;
3. goal/oracle isolation from physical inference;
4. exact source-only prefix selection and zero external selection reads;
5. exact source and three-partition population accounting;
6. source realized improvement over all four baselines;
7. each external partition improves over all four baselines;
8. every action passes the independent dispatch supervisor;
9. exact dynamic initialization and finite bounded physics;
10. strict refusals and fresh-process reproducibility.

Passing establishes only realized model-based control authority for the frozen
isolated planar slice. It does not establish hardware safety, broader task
generalization, perception, online learning, or deployment authority.
