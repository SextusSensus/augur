# Round 59 Paired-Intervention Effect Classifier Plan

Date preregistered: 2026-08-09  
Status: **preregistered before classifier-result inspection**

## Question

Can explicit classifiers trained on matched source interventions identify
quantity-specific causal effects and repair the false equivalences that raw
magnitude thresholds could not?

## Dataset

Use transition-zero paired groups from Round 50. Relative to the idle outcome,
label an effect for each quantity when its simulator difference exceeds `1e-9`:
position x, velocity x, force contact, and normal impulse.

The frozen label audit gives 50 fit examples (26 effects), 25 selection (13), 25
calibration (13), and 15 unseen-friction examples (7). The four labels coincide
on this task, but four independently serialized heads remain mandatory; no
shared-effect claim is generalized beyond this substrate.

## Inputs, fit, and selection

Each head receives the exact causal 22-feature pre-intervention state, including
the declared future action. It receives no reference outcome, magnitude-model
prediction, target, friction, trace, or future result.

Fit ridge-logistic candidates with degree `[1,2]` and ridge
`[0.01,1,100,10000]` on fit groups only. Select degree/ridge independently per
quantity by selection Brier then log loss, smaller degree, and larger ridge.
Select temperature `[0.5,0.75,1,1.5,2]` and decision threshold
`[0.3,0.4,0.5,0.6,0.7]` on selection by balanced accuracy, false-effect rate,
Brier, then closeness to 0.5. Do not refit after selection.

## Projection audit

Bind the four classifier identities to the frozen Round 58 projection semantics.
Position, velocity, and impulse predicted no-effects use the idle reference;
contact emits binary causal score. Evaluate ordered pairs, top sets, and ties on
untouched calibration and unseen groups.

## Frozen gates

1. exact Round 50/51/54/55/56/57/58 lineage, group identities, counts, labels,
   and units;
2. exact 22 causal features, four independent candidate searches, and no
   privileged/magnitude-model inference inputs;
3. weights use fit only; degree/ridge/temperature/threshold use selection only;
4. every head has calibration AUROC >=0.90, balanced accuracy >=0.90,
   false-effect rate <=0.10, Brier improvement >=20%, and ECE <=0.20;
5. every head meets the same thresholds on unseen friction;
6. projected position and velocity ordered-pair accuracy >=0.90 and top-set
   accuracy >=0.80 calibration / >=2/3 unseen;
7. projected contact/impulse ordered-pair and top-set accuracy meet the same
   thresholds; contact binary causal-score AUROC >=0.90;
8. all tied separations meet Round 58 limits, no-effect projections are exact,
   and outputs are finite/bounded;
9. cross-head substitution, wrong identity/order/dimension/unit, target/friction/
   trace/reference-outcome/magnitude injection, nonfinite state, negative-contact
   impulse, and unsigned projection are refused;
10. checkpoint, searches, probabilities, projected outcomes, metrics, refusals,
    and core evidence reproduce byte-identically while upstream stays unchanged.

## Claim boundary

Passing grants one-step paired quantity-effect classification and matched
counterfactual outcome-ranking authority on Round 50 simulation. The coincident
labels do not prove effects are universally shared. No preference objective,
multi-step planner, policy, hardware, or safety authority follows.

## Planned artifacts

- `src/paired_effect_classifier.py`;
- `configs/round59_paired_effect_classifier.json`;
- `checkpoints/round-59-paired-effect-classifiers-v0_1.json`;
- `experiments/59_paired_effect_classifier_harness.py`;
- `data/round-59-paired-effect-classifier.json`;
- `docs/rounds/59_paired_effect_classifier.md`.
