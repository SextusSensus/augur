# Round 127 Plan: Passive-Decay Receding-Horizon Control

Date preregistered: 2026-08-09  
Status: **frozen before controller execution**

## Question

Does the accepted passive-decay predictor convert closed prediction authority
into realized control advantage under the exact Round 121 protocol?

## Frozen protocol

Load the accepted Round 126 checkpoint and use the exact full ten-action ranking,
prefix `2`, goal-external objective, independent dispatch supervisor, ten-action
execution budget, contexts, goals, and mechanism identification from Round 121.
No controller setting is selected or tuned. Reuse the immutable Round 121 local,
stationary, old-fixed, and idle episode records as the baselines; their evidence
file is a frozen lineage input and no baseline outcome is recomputed or changed.

Execute the passive-decay controller on 720 source, 432 held-out-friction, 240
held-out-velocity, and 144 joint-held-out episodes. Source and every external
partition must improve over local, stationary, fixed, and idle by at least
`1%`, `1%`, `3%`, and `10%`, respectively. Every action must be supervised,
initialization acknowledged, physics finite and bounded, inference goal/oracle
isolated, and the full controller execution independently reproducible.

Passing establishes realized controller authority only for the frozen isolated
planar simulator slice. It does not establish hardware safety, perception,
online adaptation, broader tasks, or deployment authority.
