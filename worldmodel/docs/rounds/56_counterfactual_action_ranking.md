# Round 56: Counterfactual Action Ranking

Date: 2026-08-09  
Result: **not accepted (9/10 gates passed)**  
Evidence: `data/round-56-counterfactual-action-ranking.json`

## Experiment

Eight matched simulator preambles provide forty one-step interventions. Within
each group, the state is exactly identical except for the two declared future-
action coordinates. The frozen state, contact, impulse, and history-adapter
components predict the consequences of all five actions without fitting or
tuning.

The audit scores both ordered causal effects and true ties. Correctly ranking a
strong effect is insufficient if the model invents large differences between
actions that produce the same simulator outcome.

## Ordered-effect results

| Role | Outcome | Ordered-pair accuracy | Top-set accuracy |
|---|---|---:|---:|
| Calibration | Position x | 97.5% | 100% |
| Calibration | Velocity x | 100% | 100% |
| Calibration | Contact | 100% | 100% |
| Calibration | Impulse | 100% | 100% |
| Unseen friction | Position x | 100% | 100% |
| Unseen friction | Velocity x | 100% | 100% |
| Unseen friction | Contact | 100% | 100% |
| Unseen friction | Impulse | 100% | 100% |

Pooled contact AUROC is `1.0` in both roles. Predicted fast-chase contact
probability and impulse exceed retract in every paired group.

## Failed tie-stability gate

The model exceeds preregistered false-separation limits on simulator-tied pairs:

- calibration maximum tied contact-probability separation: `0.51994`;
- unseen maximum tied contact-probability separation: `0.57759`;
- unseen maximum tied velocity separation: `0.31823 m/s` versus the `0.30 m/s`
  limit.

For example, in one calibration state both `chase` and `retract` produce no
force-bearing contact, yet their predicted contact probabilities are `0.51996`
and `0.000017`. In one unseen state, tied noncontact `lateral_chase` and
`retract` receive probabilities `0.57760` and `0.000014`.

This is causal over-sensitivity: the model identifies the best intervention but
does not reliably preserve equivalence among interventions with the same
physical consequence. A planner could exploit these artificial differences.

## Decision and boundary

No counterfactual action-ranking authority is accepted. The strong ordered-pair
results remain diagnostic evidence, but the tie-stability gate cannot be waived.
Round 55 closed rollout authority remains intact and unchanged.

Not accepted: objective construction, action optimization, planning, policy,
hardware transfer, or safety.

## Reproducibility

- core SHA-256:
  `dea9ce70602509f728764b7b70dcfffcc5a92b5bc7e641683457387d342bfad6`;
- evidence SHA-256:
  `9f79ef08750293eb0f41a7662983ab9a78e74be0c066990e9bbc77675fe622d1`;
- all upstream artifacts remained unchanged and child-process output matched.

## Next falsifiable step

Build a causal effect factorization with an explicit no-effect/tie region. Use
source paired groups only to learn whether an action changes each quantity, then
predict magnitude conditionally on an effect. Require calibrated equivalence and
ordered-effect preservation on untouched matched groups before planner use.
