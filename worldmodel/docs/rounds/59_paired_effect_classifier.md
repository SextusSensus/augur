# Round 59: Paired-Intervention Effect Classifiers

Date: 2026-08-09  
Result: **not accepted (7/10 gates passed)**  
Evidence: `data/round-59-paired-effect-classifier.json`

## Model

Four independently serialized causal-effect heads were trained on 50 matched fit
interventions and selected on 25 source-selection interventions. The four labels
happen to coincide on this task, but no shared-label generalization is claimed.

Every head independently selected:

- degree-2 causal features;
- ridge `1.0`;
- temperature `1.5`;
- decision threshold `0.7`.

No reference outcome or magnitude prediction enters classifier inference.

## Calibration result

All four heads achieve the same untouched calibration result:

- AUROC `1.0`;
- balanced accuracy `1.0`;
- false-effect rate `0%`;
- Brier score `0.01617`, a 93.52% prevalence-baseline improvement;
- ECE `0.07387`.

Projected calibration ties become exact for every quantity. Position ordered-
pair accuracy is 97.5%; velocity, contact, and impulse are 100%, with all top
sets correct.

## Unseen failure

On unseen friction, each head has:

- AUROC `0.98214`;
- balanced accuracy `0.9375`;
- Brier improvement 69.49%;
- ECE `0.13055`;
- false-effect rate `12.5%`, above the 10% gate.

The single false positive is the `idle` reference action in paired group
`interpolation_test-f0.95-g00`. By definition, idle relative to itself has no
effect, yet all learned heads classify it as an effect. State and impulse
ranking/ties otherwise transfer, but binary contact projection turns this error
into tied separation `1.0` and lowers unseen contact ordered-pair accuracy to
81.25%.

## Scientific interpretation

Learning paired causal labels substantially improves calibration and removes
nearly all false equivalences. The remaining failure is not an ambiguous
physical case: a reference intervention cannot differ from itself. Treating that
identity as a learnable statistical pattern permits an impossible prediction
under external state shift.

The next model must encode `effect(reference,reference)=false` as a mathematical
invariant before applying learned heads to non-reference actions.

## Decision and boundary

No paired-effect or counterfactual planning authority is accepted. Round 55
closed rollout remains accepted. The learned heads are diagnostic checkpoints,
not authorized planner inputs.

## Reproducibility

- core SHA-256:
  `5a190f1cf024d4e6888c5cd481007a34316da8d1115b42553d6b3cf750eb636d`;
- checkpoint file SHA-256:
  `5186ee8f20022755e8d0829aeda77f5ac37d183dd5b181c7fb50bdb96214ae3d`;
- evidence file SHA-256:
  `d828edd3e0b8f0799bed80105ef34c1d18dd5ecc696cc5dc6e1fa4f4d66161fe`.

## Next falsifiable step

Add an identity-bound reference-action invariant that forces all effect
probabilities/events to zero when candidate action equals the declared reference.
Freeze the learned heads unchanged and repeat calibration/unseen projections;
do not add action-specific overrides for any non-reference action.
