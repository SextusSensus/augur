# Round 58: Quantity-Specific Effect Factorization

Date: 2026-08-09  
Result: **not accepted (8/10 gates passed)**  
Evidence: `data/round-58-quantity-specific-effect-factorization.json`

## Experiment

Round 58 replaces Round 57's global gate with four independently selected
source-only thresholds. The selected artifact uses:

- position x deviation threshold: `0.005 m`;
- velocity x deviation threshold: `0.20 m/s`;
- contact probability threshold: `0.5`;
- impulse deviation threshold: `0.05 N*s`.

No component weights change. No-effect state quantities and impulse project to
their idle references; contact projects to a binary causal score so raw forecast
probability cannot masquerade as a planner-authorized causal magnitude.

## What passed

- all lineage, candidate, artifact, ranking, refusal, and reproducibility gates;
- calibration/unseen top-set accuracy is at least 80%/100% for every quantity;
- unseen ordered-pair accuracy is 100% for position, velocity, and impulse and
  93.75% for contact;
- impulse effect classification is perfect on unseen friction, with zero tied
  separation;
- all no-effect projections are exact.

## Failed effect-classification gate

| Quantity | Calibration balanced / false-effect | Unseen balanced / false-effect |
|---|---:|---:|
| Position x | 83.33% / 33.33% | 87.5% / 25.0% |
| Velocity x | 91.99% / 8.33% | 93.75% / 12.5% |
| Contact | 95.83% / 8.33% | 93.75% / 12.5% |
| Impulse | 96.15% / 0% | 100% / 0% |

Raw predicted deviation is therefore not a sufficiently reliable estimator of
whether a causal effect exists, especially for position.

## Failed tie-stability gate

Binary contact projection makes correct equivalences exact, but a single false
contact-effect classification creates separation `1.0` between simulator-tied
actions. Unseen velocity tie separation also remains `0.31823 m/s`, above the
`0.30 m/s` limit. Thresholding a biased score cannot repair its classification
errors.

## Decision and boundary

No quantity-specific counterfactual authority is accepted. Round 58 validates
the independent projection interface and shows that impulse can satisfy it, but
joint authority requires every required quantity. Round 55 closed rollout
authority remains unchanged; no planner may consume counterfactual scores.

## Reproducibility

- adapter identity:
  `0691f79bd87ee818a2758f8e583a241c65272dc8362bd1f47d2e7b72b474b069`;
- adapter file SHA-256:
  `3d43155b18603069287e8b7466594a498fc900ab589452557aaed39963671df3`;
- core SHA-256:
  `7836935f9d472cf502e918c0ab0045d79f744371b0c4c4bd5c0bf2c95420602e`;
- evidence SHA-256:
  `3fd8ccd9dd7bf1835ab8efdee153dec9aa709f215778b9cc0e1bec62b6307cc3`.

## Next falsifiable step

Build an explicit paired-intervention effect classifier for each quantity using
source fit groups, select/calibrate on source selection groups, and leave paired
calibration/unseen groups untouched. The classifier must predict causal labels
from state and action—not threshold the magnitude model's own deviation.
