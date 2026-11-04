# Round 99 Plan: Same-Depth State Branching

Date preregistered: 2026-08-09  
Status: no Round 99 branches generated or model evaluated

## Intervention

Replace Round 98's uniquely identifying depths with four distinct four-action
histories: idle, sustained push, alternating arcs, and push/retract. Progress is
therefore exactly `0.4` for every row. For every context and anchor, independently
reset and replay each of twelve program siblings, verify one exact sibling
pre-state digest, and execute the unchanged four-action branch.

The audit additionally requires exactly four distinct anchor-state digests per
context. Thus neither progress nor a shared state can collapse the anchor
intervention. The same program library is crossed with every anchor.

## Frozen model and gates

Reuse the Round 97 factorized goal-independent runtime, the Round 98 row counts,
whole-friction split, physical scales, analytic objectives, ridge candidates,
and all thresholds unchanged. Require 2,304 rows, 192 groups, twelve siblings,
one digest per sibling group, four anchor digests per context, and one progress
value `0.4`; source/untouched physical error at most 0.50; state and mechanism
ablation degradation at least 10%; source/untouched regret at most 0.15 and
untouched Spearman rho at least 0.40; strict refusals, oracle isolation,
immutable lineage, finite outputs, and independent reproduction.

Passing authorizes only same-depth matched-state four-step physical prediction
and offline analytic ranking in the planar simulator. It does not authorize
closed-loop control, hardware, or deployment.
