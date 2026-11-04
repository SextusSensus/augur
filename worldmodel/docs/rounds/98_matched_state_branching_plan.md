# Round 98 Plan: Matched-State Counterfactual Branching

Date preregistered: 2026-08-09  
Status: branch protocol fixed; no Round 98 branches generated or evaluated

## Causal design

Round 97 confounded current state with depth and future program. Round 98 crosses
state and action explicitly. For every factorial context, replay four fixed
anchor histories after the causal probe. From each anchor, independently reset
and replay the same prefix for each of the twelve frozen candidate programs,
then execute that program's first four actions.

The simulator has no snapshot API, so exact sibling identity is verified by a
canonical SHA-256 digest of robot position, object position, and object velocity
immediately before branching. All twelve siblings must have one identical digest
or the group is invalid. Candidate actions are padded with six idle actions for
the existing ten-action schema. The physical target is four-step terminal
displacement, velocity, and cumulative impulse.

## Population and isolation

Four anchors x twelve branches x 30 source contexts yield exactly 1,440 source
rows. The same design over 18 interpolation contexts yields 864 sealed rows.
All siblings from one anchor remain together because validation holds out whole
friction values. External branches do not participate in architecture, ridge,
scale, or threshold selection.

## Model and gates

Reuse the Round 97 goal-independent factorized runtime and identical full,
no-state, and no-mechanism ridge candidates. Select by worst whole-friction
physical error. Reconstruct four analytic goal rankings at every anchor.

Require exact row counts, twelve siblings per group, one pre-state digest per
group, branch continuity, and immutable lineage; source/untouched physical error
at most 0.50; state and mechanism ablations at least 10%; source/untouched
ranking regret at most 0.15 and untouched Spearman rho at least 0.40; finite
nonnegative outputs, oracle isolation, strict refusals, and independent-process
reproduction.

Passing authorizes matched-state four-step physical outcome prediction and
offline analytic ranking in the isolated simulator. It does not authorize a
closed-loop controller, hardware, or deployment.
