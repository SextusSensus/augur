# Round 61: Dimensioned One-Step Task Objective

Date: 2026-08-09  
Result: **accepted (10/10 gates passed)**  
Evidence: `data/round-61-dimensioned-task-objective.json`

## Objective

Round 61 separates preference from physical prediction. For the explicit task
of moving the object in positive x while discouraging contact, impulse, and
command effort, the frozen dimensionless utility is:

`U = dx/0.02m - 0.10*C - 0.10*J/(0.20N*s) - 0.05*||a||/(1.50m/s)`.

Higher is better. Exact utility ties use lexicographic action-name ordering.
Position x, binary contact causal score, normal impulse, and action vector are
identity-bound to Round 60 authority. Velocity is not consumed.

## Results

| Role | Groups | Top-set accuracy | Pairwise utility ordering | Mean regret | Maximum regret | Noninferior to idle |
|---|---:|---:|---:|---:|---:|---:|
| Calibration | 5 | 100% | 94% | `0` | `0` | 100% |
| Unseen friction | 3 | 100% | 100% | `0` | `0` | 100% |

The model-selected action equals a simulator-optimal action in all eight matched
groups. Every selection remains unchanged under independent ±20% perturbations
of contact, impulse, and action weights.

## Important diversity limitation

`fast_chase` is optimal and selected in every audited group. Therefore this
round strongly validates dimensional objective construction, authority binding,
utility ordering, and regret computation, but it does not demonstrate decisions
that change across goals, constraints, or physical states.

## Accepted claim and boundary

Accepted: **one-step action selection for the fixed positive-x objective on
matched Round 50 simulation**.

Not accepted: a general reward model, diverse goal conditioning, multi-step
planning, policy learning, hardware deployment, or safety.

## Identities

- objective identity:
  `0cc355f6afaf661a2bcbe9008cd2b2bb5e593aada17f56a2b2bfa5777cbb89b4`;
- objective file SHA-256:
  `7ad01736897df3d377674f9224c999831cce7f041af756ae27e7ce8c71534a20`;
- core evidence SHA-256:
  `dccc298b8019f053f7c6a4a67c92105430c81a7fb1fca67eefb02261a45d6fad`;
- evidence file SHA-256:
  `a81ed9598dbfb17c147f4274a2fd4178a4d3ada92f0a65358067fda7c60d9eb1`.

## Next falsifiable step

Create a matched decision-diversity substrate with multiple explicit goals and
cost regimes where at least three actions are simulator-optimal across groups.
Keep objective parameters declared inputs, not learned hidden preferences, and
require goal-conditioned selection transfer before multi-step search.
