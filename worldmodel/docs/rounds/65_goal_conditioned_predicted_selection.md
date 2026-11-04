# Round 65: Goal-Conditioned Predicted Selection

Date: 2026-08-09  
Result: **rejected (9/10 gates passed)**  
Evidence: `data/round-65-goal-conditioned-predicted-selection.json`

## Model

A nine-feature, friction-blind physical model predicts displacement, contact,
and impulse. Thirty degree/ridge/contact-threshold candidates were selected by
five-fold leave-one-source-context-out goal regret. The winner was degree 2,
ridge `1.0`, and contact threshold `0.25`, then refit on all 35 source trials.
Goals remain outside the learned model.

## Results

| Metric | Calibration | Unseen friction |
|---|---:|---:|
| Top-action accuracy | 60.00% | 66.67% |
| Mean normalized regret | 0.02883 | 0.01808 |
| Maximum normalized regret | 0.40690 | 0.26112 |
| Pairwise utility accuracy | 95.08% | 94.18% |
| Displacement improvement | 87.32% | 85.16% |
| Impulse improvement | 60.18% | 61.99% |
| Contact balanced accuracy | 100% | 100% |

Only the joint top-action gate failed: calibration required 75%. External top
accuracy passed its 60% threshold, and all regret, ordering, physical accuracy,
causal-boundary, refusal, and reproducibility gates passed.

## Error diagnosis

Five source errors and two unseen errors arise because the unconstrained model
selects `retract` instead of `idle` for hold or micro-placement goals. From the
declared positive surface gap, both stationary and retreating commands are
non-interacting; the object should have zero action-caused displacement,
contact, and impulse. The learned regression invents a tiny difference, which
overcomes the small effort cost and reverses the choice. Remaining errors
include meaningful controlled/rapid placement confusions and are not covered by
this invariant.

## Claim boundary

The outcome model transfers strongly and produces low-regret choices, but no
learned action-selection authority is accepted because the frozen source
top-action gate failed. Multi-step planning, hardware, safety, and deployment
remain out of scope.

## Identities

- checkpoint identity: `4504cd3d637e3317404d46e20a2d44036480a314dc75da314d3a504b160df138`;
- checkpoint file SHA-256: `8f607743cc650777f61c46aac7fbdb38ddf66bf5e04ef2d7c79d055e02d813f`;
- core audit SHA-256: `5e7822d234ede263af1f56df0924abf0d3d64138ec036f8bdce0d677f9dbb461`;
- evidence file SHA-256: `366c40656fbb398ffd4e47248a8a0150b3b15935eae93d9fb58bfc9fe7ba368c`.

## Next falsifiable step

Identity-bind a geometric no-interaction projection for actions whose x
velocity is nonpositive while the pusher and object have positive separation.
Require exact zero object effect, byte-identical approaching-action predictions,
and rerun all Round 65 gates without refitting or threshold changes.
