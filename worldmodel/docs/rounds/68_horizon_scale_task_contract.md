# Round 68: Horizon-Scale Task Contract

Date: 2026-08-09  
Result: **accepted (10/10 gates passed)**  
Evidence: `data/round-68-horizon-scale-task-contract.json`

## Objective

Round 68 defines six three-transition tasks using terminal displacement and
velocity, overshoot, scheduled intermediate progress, cumulative contact and
impulse, and summed action effort. All terms are explicitly dimensioned and the
suite is identity-bound to the immutable Round 67 tree. The audit scores all
343 sequences for each of 48 task-context pairs without rerunning the simulator
or reading a learned-model prediction.

## Results

| Scope | Distinct first actions | Dominant fraction |
|---|---:|---:|
| Calibration | 6 | 50.00% |
| Unseen friction | 4 | 44.44% |
| Overall | 6 | 47.92% |

Every context selects exactly three distinct first actions across the six
tasks. Overall counts are `idle` 23, `cautious_push` 12, `retract` 7,
`steady_push` 4, `left_arc` 1, and `right_arc` 1. Hold begins with idle in all
eight contexts; rapid delivery never begins with idle. Unique-sequence margin
coverage is 83.33%, above the frozen 75% threshold. Some exact ties remain, so
the minimum margin is zero and lexicographic tuple ordering remains necessary.

## Scientific interpretation

Round 67 and Round 68 isolate two different requirements. A continuous physical
tree supplies possible futures; a horizon-scale task contract makes those
futures decision-identifying. Terminal state alone is insufficient when action
order and waiting matter. Intermediate progress and terminal velocity provide
the temporal semantics needed to distinguish plans.

## Accepted claim and boundary

Accepted: an oracle-identifiable, decision-diverse three-transition planning
benchmark with explicit dimensioned task semantics.

Not accepted: learned recursive outcome prediction, learned or model-based
planning, closed-loop policy execution, hardware, safety, or deployment.

## Identities

- task-suite identity: `57d8feeab2185dfcd07b83a2ad2efa3b8eb961b4c80dfffd9072979203fdcca8`;
- suite file SHA-256: `a0277e8b3d7452510482c2fb00575cbafe7e14c8116a794c2b6c2b2465201aac`;
- core audit SHA-256: `3095f897b2c2846fde2a5f5084fedea573c7b3fc122f27b05593254eb5d089ef`;
- evidence file SHA-256: `4d325af137c6fad58d8f48e11e0d02fb68401fc709d6af415a259d6236d9075f`.

## Next falsifiable step

Audit whether the Round 66 physical model has authority on every recursive tree
node required by horizon search. Define a source-only support contract over the
nine deployable features, quantify calibration and unseen node coverage by
depth, and require abstention rather than extrapolation before comparing learned
receding-horizon plans with these oracle plans.
