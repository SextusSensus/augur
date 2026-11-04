# Round 60: Reference-Effect Invariant

Date: 2026-08-09  
Result: **accepted (10/10 gates passed)**  
Evidence: `data/round-60-reference-effect-invariant.json`

## Accepted contract

Round 60 binds the frozen Round 59 classifiers to the algebraic identity
`effect(reference,reference) = false`. The reference is action `idle` with vector
`[0,0] m/s`. Every matching input returns probability `0` and event `false` for
all four quantities. Name/vector disagreement is refused. Every non-reference
action uses the exact Round 59 head, temperature, and threshold unchanged.

## Classifier results

| Role | AUROC | Balanced accuracy | False effects | Brier improvement | ECE |
|---|---:|---:|---:|---:|---:|
| Calibration | `1.0` | 100% | 0% | 95.86% | `0.05160` |
| Unseen friction | `1.0` | 100% | 0% | 87.57% | `0.10258` |

Every reference row is exactly zero across fit, selection, calibration, and
unseen roles. All non-reference probabilities/events are byte-identical to
single-row frozen Round 59 inference.

## Counterfactual projection results

| Role | Position ordered/top | Velocity ordered/top | Contact ordered/top/AUROC | Impulse ordered/top |
|---|---:|---:|---:|---:|
| Calibration | 97.5% / 100% | 100% / 100% | 100% / 100% / `1.0` | 100% / 100% |
| Unseen friction | 100% / 100% | 100% / 100% | 100% / 100% / `1.0` | 100% / 100% |

Maximum tied separation is exactly zero for every quantity in both roles. The
reference projection is exact and all outputs are finite and bounded.

## Scientific meaning

This is not post-hoc action memorization. It encodes an identity true by
definition and lets learning handle contingent non-reference effects. The
hybrid eliminates the external failure without altering learned non-reference
behavior.

## Accepted claim and boundary

Accepted: **one-step matched quantity-effect classification and counterfactual
action-outcome ranking authority on the Round 50 simulated task**.

The four labels coincide only on this substrate; the interface remains quantity-
specific. The causal score does not state which consequence is useful or safe.
No objective, multi-step planning, policy, hardware transfer, or safety authority
is accepted.

## Identities

- contract identity:
  `8d795bfbd6fcef0e097b2f7fb02dd90bc0ceab30e972715d62d897ac6dfcb7ec`;
- contract file SHA-256:
  `0b9a712f98953b8630b49a7254ac4efc9e743389549fb2a5f8eb24ef79bd7789`;
- core evidence SHA-256:
  `1f74465fb2007953db844f22c737c686173be77afcb7bd4f997246da1a31c6e1`;
- evidence file SHA-256:
  `d40875fb4a35fe700f3c5b64d1a75d5a127b413d6ac55419fd13000e01b0650d`.

## Next falsifiable step

Define a separate dimensioned task-objective contract rather than treating any
predicted quantity as inherently desirable. Start with one-step object progress
under explicit contact/impulse costs, preregister weights and units, then audit
whether model-selected actions match simulator-optimal actions on paired states.
