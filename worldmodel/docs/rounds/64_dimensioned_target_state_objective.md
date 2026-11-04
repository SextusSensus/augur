# Round 64: Dimensioned Target-State Objective

Date: 2026-08-09  
Result: **accepted (10/10 gates passed)**  
Evidence: `data/round-64-dimensioned-target-state-objective.json`

## Objective

Round 64 replaces unbounded progress preference with explicit terminal task
semantics. For displacement `dx`, target `g`, binary contact `C`, impulse `J`,
and action `a`, the dimensionless utility is:

`U = -|dx-g|/e - w_o max(dx-g,0)/o - w_c C - w_j J/(0.20 N*s) - w_a ||a||/(1.50 m/s)`.

The six frozen goals range from holding position through precise, controlled,
gentle, and rapid placement. They were declared before inspecting Round 63
per-action outcomes. No simulator or world-model prediction was run.

## Results

| Role | Distinct selected actions | Dominant fraction | Decisions |
|---|---:|---:|---:|
| Calibration | 5 | 33.33% | 30 |
| Unseen friction | 6 | 33.33% | 18 |
| Overall | 6 | 33.33% | 48 |

Overall selections were: `idle` 16, `cautious_push` 10, `left_arc` 10,
`right_arc` 7, `steady_push` 4, and `fast_push` 1. Every context selected at
least three actions across goals. Unique-optimum margin coverage was 97.92%; the
single smaller margin produced a minimum of `0.009828`, while the preregistered
75% coverage threshold passed.

## Scientific interpretation

The same frozen physical outcomes that failed Round 63 become decision-diverse
when the task specifies where the object should end, not merely that it should
move farther. This validates a core embodied-intelligence separation:

- the world model predicts physical consequences;
- the task contract declares desired terminal state and costs;
- selection compares predicted consequences against that contract.

Intermediate and oblique controls are now rational rather than artificially
favored. This supports the benchmark design, not yet the model's ability to
choose them.

## Accepted claim and boundary

Accepted: a dimensioned, target-conditioned oracle benchmark with diverse
optimal actions across calibration and unseen-friction contexts.

Not accepted: prediction-based action selection, goal-conditioning learned by a
model, planning, policy execution, hardware, safety, or deployment.

## Identities

- objective-suite identity: `a98fbb1582f7659ce8fbdc24fe89ff016e2048f48e4664e66489e5cdd6be45a5`;
- suite file SHA-256: `16ecbbddeda632df35e47e68a9233a00b667f68cef495a9461a134991174dcbe`;
- core audit SHA-256: `5082c9f22829a566d0c84b0b8bad5d42b2f164dc609b5659ebede53fc48c2c41`;
- evidence file SHA-256: `6e39f2981e29afb3b2f0869d5dff0a3262cad947db32b4acdffd9a22e0684106`.

## Next falsifiable step

Train or compose a goal-conditioned selector using only authorized predicted
outcomes, not oracle targets. Compare its top action, full utility ordering, and
normalized regret against this frozen benchmark, with calibration-only model
selection and untouched unseen-friction evaluation.
