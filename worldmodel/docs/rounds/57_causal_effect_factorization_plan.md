# Round 57 Causal Effect/No-Effect Factorization Plan

Date preregistered: 2026-08-09  
Status: **preregistered before projected calibration/unseen inspection**

## Question

Can an explicit source-selected effect gate preserve the frozen model's genuine
action ordering while projecting physically equivalent no-effect actions onto a
shared outcome?

## Factorization

For matched transition-zero interventions, factor each prediction as:

`effect probability -> effect event -> conditional outcome magnitude`.

Use the frozen Round 51 contact probability as the effect score. Select one
threshold from `[0.50,0.60,0.70,0.80,0.90,0.95]` using only Round 50 `selection`
paired groups. The `idle` intervention is the group reference.

For a predicted no-effect action:

- position and velocity equal the frozen model's idle-reference predictions;
- projected contact probability, event, and impulse equal zero.

For a predicted effect action, retain the frozen state prediction and contact
probability and materialize impulse with the frozen Round 54 model. This is a
causal projection layer; no dynamics/contact/impulse weights are updated.

## Labels and selection

An intervention has a real effect when any simulator outcome differs from idle
by more than `1e-9` in object position, object velocity, contact, or impulse.
Selection maximizes the minimum ordered-pair accuracy across position x,
velocity x, contact, and impulse; then minimum top-set accuracy; then minimizes
the worst normalized tied separation; ties choose the lower threshold.

Calibration and unseen-friction paired groups remain untouched until authority
and external audit.

## Frozen gates

1. exact Round 50/51/54/55/56 lineage and component identities;
2. exact candidate thresholds, idle reference, effect labels, and source-
   selection objective;
3. artifact contains only identities, threshold, reference action, units, and
   projection semantics; no learned component weights change;
4. effect balanced accuracy >=0.90 and false-effect rate <=0.10 on calibration
   and unseen friction;
5. position and velocity ordered-pair accuracy >=0.90 and top-set accuracy
   >=0.80 calibration / >=2/3 unseen;
6. contact pooled AUROC >=0.90, ordered-pair accuracy >=0.90, and top-set
   accuracy meets the same role thresholds;
7. impulse ordered-pair accuracy >=0.90 and top-set accuracy meets the same role
   thresholds;
8. maximum tied separation is <=`0.02 m`, `0.30 m/s`, `0.30` probability, and
   `0.10 N*s`; outputs are finite, bounded, nonnegative, and exactly reference/
   zero for predicted no-effect actions;
9. calibration/test threshold selection, non-idle reference substitution, wrong
   identities/units/action dimension, non-action mutation, target/friction/
   trace injection, and unsigned projection are refused;
10. artifact, selection trace, interventions, metrics, refusals, and core
    evidence reproduce byte-identically in another process while upstream
    artifacts remain unchanged.

## Claim boundary

Passing grants one-step matched counterfactual effect/no-effect and outcome-
ranking authority on this simulated task. It does not define preferences,
multi-step action value, a planner, a policy, hardware transfer, or safety.

## Planned artifacts

- `src/causal_effect_adapter.py`;
- `configs/round57_causal_effect_factorization.json`;
- `checkpoints/round-57-causal-effect-adapter-v0_1.json`;
- `experiments/57_causal_effect_factorization_harness.py`;
- `data/round-57-causal-effect-factorization.json`;
- `docs/rounds/57_causal_effect_factorization.md`.
