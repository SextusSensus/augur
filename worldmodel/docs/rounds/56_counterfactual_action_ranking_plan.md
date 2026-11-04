# Round 56 Counterfactual Action-Ranking Plan

Date preregistered: 2026-08-09  
Status: **preregistered before counterfactual-result inspection**

## Question

From one matched physical state, does intervening only on the declared future
action make the frozen model rank next-state, contact, and impulse consequences
in the same order as paired simulator interventions?

## Matched intervention design

Use transition zero from each Round 50 calibration and unseen-friction paired
group. Each group contains five simulator runs with an identical preamble and
one distinct first action. Require that the 22-feature states are exactly equal
outside `future_action_x/y` (indices 14-15).

Construct every model intervention from one canonical group state by replacing
only those two action coordinates with the realized paired candidate. Do not
read another action's target while constructing an input. Load the frozen Round
51 state/contact and Round 54 impulse checkpoints; use the Round 55 threshold
and adapter identities without training or tuning.

## Outcomes and ties

Audit rankings independently for:

- next object x position;
- next object x velocity;
- contact probability/event;
- unconditional normal impulse.

For continuous outcomes, a simulator pair is ordered only when its absolute
difference exceeds `1e-9`; otherwise it is a true tie. Ordered-pair accuracy is
the fraction of predicted signs matching simulator signs. Top-set accuracy
passes when the predicted top action belongs to the simulator's tied maximum
set. Tied pairs are separately audited for false differentiation.

## Frozen gates

1. exact Round 50/51/54/55 lineage and state/contact/impulse/adapter identities;
2. exactly 8 paired groups and 40 interventions, with five unique actions per
   group and exact non-action state equality;
3. counterfactual construction changes only indices 14-15, preserves derived
   state invariants, and performs zero target/friction/trace reads at inference;
4. position ordered-pair accuracy >=0.90 and top-set accuracy >=0.80 on
   calibration and >=2/3 on unseen friction;
5. velocity ordered-pair accuracy and top-set accuracy meet the same thresholds;
6. pooled contact AUROC >=0.90, contact top-set accuracy meets the same role
   thresholds, and predicted fast-chase probability exceeds retract in every
   group;
7. unconditional impulse ordered-pair accuracy >=0.90, top-set accuracy meets
   the same thresholds, and fast-chase impulse exceeds retract in every group;
8. all predictions are finite/nonnegative/bounded; on simulator-tied pairs,
   maximum false separation is <=`0.02 m` position, <=`0.30 m/s` velocity,
   <=`0.30` contact probability, and <=`0.10 N*s` impulse;
9. target/friction/trace/future-result injection, non-action mutation, malformed
   groups, wrong action dimension, changed identities, and unsigned adapter use
   are refused;
10. interventions, rankings, tie diagnostics, refusals, and core evidence
    reproduce byte-identically in another process while upstream artifacts stay
    unchanged.

## Claim boundary

Passing grants one-step counterfactual action-outcome ranking on matched Round 50
states. It does not define which outcome is desirable, combine outcomes into an
objective, select multi-step plans, authorize a policy, or establish hardware or
safety validity.

## Planned artifacts

- `configs/round56_counterfactual_action_ranking.json`;
- `experiments/56_counterfactual_action_ranking_harness.py`;
- `data/round-56-counterfactual-action-ranking.json`;
- `docs/rounds/56_counterfactual_action_ranking.md`.
