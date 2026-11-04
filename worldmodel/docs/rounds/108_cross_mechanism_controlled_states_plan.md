# Round 108 Plan: Cross-Mechanism Controlled States

Date preregistered: 2026-08-09  
Status: factorial state/mechanism design and gates frozen; no generation, fit, or external audit evaluated

## Causal experiment

Run the isolated `fast_push` probe once per friction mechanism, retain only its
observable latent, and reset. Construct twelve task states directly from the
Cartesian product of surface gap `{0,0.01,0.03,0.06} m` and lateral offset
`{-0.03,0,0.03} m`. Object position and velocity are exactly zero; robot pose
is computed from object half-side, pusher radius, gap, and offset. Settle, then
branch the unchanged twelve candidate programs for four steps.

Cross the exact same twelve task states with five source frictions and three
untouched interpolation frictions. Canonical task-state digests must be identical
across mechanisms for each grid cell. This removes history, depth, and state-as-
mechanism proxies. Initial object velocity is deliberately zero in this causal
slice and remains an explicit limitation.

Exact expected population: 96 state-mechanism groups and 1,152 rows; 60 source
groups/720 rows/3,960 sibling pairs; 36 untouched groups/432 rows. Progress is
zero. Every sibling group has one pre-state digest, and every grid state has one
digest across all eight mechanisms.

## Frozen model and gates

Use the Round 106 `contact_time` residual without Round 107's rejected three-way
expansion. Cross ridge `{10,100}` and absolute weight `{0.1,1}`. Refit the frozen
Round 101 absolute architecture within whole-friction source folds. Require
source physical error at most `0.50`, state and mechanism pair-error degradation
at least `10%`, and all unchanged physical, regret, Spearman, integrability,
isolation, refusal, lineage, and reproducibility gates.

Passing authorizes only this zero-initial-velocity, controlled-state, offline
four-step planar mechanism slice. It does not authorize general dynamics,
closed-loop control, safety, hardware, or deployment.
