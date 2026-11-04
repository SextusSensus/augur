# Round 57: Causal Effect/No-Effect Factorization

Date: 2026-08-09  
Result: **not accepted (8/10 gates passed)**  
Evidence: `data/round-57-causal-effect-factorization.json`

## Experiment

Round 57 adds a weight-free projection layer over the frozen state, contact,
impulse, and history components. A source-selection threshold decides whether an
action has an effect. Predicted no-effect actions receive the idle-reference
state and exactly zero contact/impulse; predicted effect actions retain their
raw model outputs.

Six thresholds were evaluated on source-selection paired groups only. The
preregistered objective selected `0.5`: it preserved 92.86% minimum ordered-pair
accuracy, whereas thresholds `0.6-0.8` reduced that minimum to 85.71%.

## What improved

The projection preserved strong outcome rankings:

- calibration position/velocity/contact/impulse top-set accuracy: 100%;
- unseen position/velocity/contact/impulse ordered-pair and top-set accuracy:
  100%;
- unseen tied velocity separation fell from Round 56's `0.31823 m/s` to
  `0.16517 m/s`;
- no-effect projections were exactly reference state, zero contact, and zero
  impulse.

## Failed gates

### Effect classification transfer

Calibration balanced accuracy is 95.83% with 8.33% false effects, but unseen
false-effect rate is 12.5%, above the 10% gate.

### Tie stability

Maximum tied contact separation remains `0.51996` on calibration and `0.57760`
on unseen friction, above the `0.30` limit. A single global effect decision is
the wrong factorization: an action can materially change position or velocity
while remaining tied for contact, so retaining all raw quantity outputs after
one global gate preserves quantity-specific false effects.

Selection confirms the limitation. Even threshold `0.8`, which eliminates
selection false-effect events, retains a worst normalized tie violation of
3.23 because globally effective actions can still be contact-equivalent.

## Decision and boundary

No counterfactual effect or planner authority is accepted. Round 55 bounded
closed rollout remains accepted. Round 57 demonstrates that causal authority
must be granted independently by predicted quantity, matching the project's
earlier quantity-specific authority principle.

## Reproducibility

- adapter identity:
  `6e2f05bd9e148486e52b7bbf759be36393182bd196064a5742cf85321ec03db4`;
- adapter file SHA-256:
  `a8bf6104f870808aaaadc3afad8d3b878c362f2a90f96e8be78317d69db5ce39`;
- core SHA-256:
  `95601c104b2a0211f1f62a0982a8882e532a89981e6c6e22a98b8b35d7d3b1c6`;
- evidence SHA-256:
  `0d85920cfeefd6d12aba97b5b0ed1f35ddbe6f9ad41a486a6e4d3c6e91348136`.

## Next falsifiable step

Replace the global gate with quantity-specific effect decisions for position,
velocity, contact, and impulse. Each quantity must learn/calibrate its own
no-effect region from source paired interventions and independently preserve
ties and ordered effects on untouched groups.
