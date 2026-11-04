# Round 60 Reference-Effect Invariant Plan

Date preregistered: 2026-08-09  
Status: **preregistered before invariant-bound result inspection**

## Question

Does binding the frozen Round 59 classifiers to the algebraic identity
`effect(reference,reference)=false` repair external causal equivalence without
changing any learned non-reference behavior?

## Frozen contract

- load the exact four Round 59 heads and identities without refitting;
- declare reference action name `idle` and vector `[0,0] m/s`;
- when both name and vector match, return effect probability `0` and event
  `false` for all four quantities without evaluating a head;
- for every non-reference action, return the exact frozen head probability and
  threshold decision;
- refuse name/vector disagreement rather than silently treating it as reference;
- bind the contract to the Round 59 checkpoint file and all four head identities.

No action-specific rule other than reference identity is permitted.

## Frozen gates

1. exact Round 50-59 lineage, Round 59 checkpoint file, four head identities,
   reference name/vector, units, and feature order;
2. zero weight/control changes and byte-identical non-reference probabilities/
   events relative to Round 59 heads;
3. every reference row returns exact zero probability/event in fit, selection,
   calibration, and unseen roles;
4. every head has calibration AUROC >=0.90, balanced accuracy >=0.90,
   false-effect rate <=0.10, Brier improvement >=20%, and ECE <=0.20;
5. every head meets the same thresholds on unseen friction;
6. invariant-bound projected position/velocity ordered-pair accuracy >=0.90 and
   top-set accuracy >=0.80 calibration / >=2/3 unseen;
7. projected contact/impulse meet the same ranking/top thresholds and contact
   binary causal-score AUROC >=0.90;
8. all Round 58 tie limits pass, reference/no-effect projections are exact, and
   every output is finite and bounded;
9. reference name/vector mismatch, alternate reference, changed head/checkpoint
   identity, target/friction/trace/magnitude/reference-outcome injection,
   nonfinite state, and unsigned use are refused;
10. contract, probabilities, projections, metrics, refusals, and evidence
    reproduce byte-identically while all upstream artifacts remain unchanged.

## Claim boundary

Passing grants one-step matched quantity-effect classification and
counterfactual outcome-ranking authority on this simulated task. The invariant
does not authorize preferences, multi-step planning, policy, hardware, or safety.

## Planned artifacts

- `src/reference_effect_contract.py`;
- `configs/round60_reference_effect_invariant.json`;
- `checkpoints/round-60-reference-effect-contract-v0_1.json`;
- `experiments/60_reference_effect_invariant_harness.py`;
- `data/round-60-reference-effect-invariant.json`;
- `docs/rounds/60_reference_effect_invariant.md`.
