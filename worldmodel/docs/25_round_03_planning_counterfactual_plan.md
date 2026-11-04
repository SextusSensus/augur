# Round 03 Planning And Counterfactual Plan

This document previews the third implementation round. It should only be used
after Round 01 contracts and Round 02 math/physics grounding have evidence.

Round 03 introduces planning pressure, but still within a narrow and testable
scope. The goal is not to build a universal planner. The goal is to prove that
the worldmodel can compare candidate futures and revise choices when state,
constraints, or uncertainty change.

## Round Target

Round 03: Candidate Futures And Plan Revision

Goal:

Add the smallest useful planning layer that can evaluate multiple possible
actions, compare predicted futures, reject unsafe or blocked futures, and revise
a plan after new observations.

## Prerequisites

Round 03 may begin only after:

- Round 01 contract harness passes,
- Round 02 grounding harness passes,
- quantities and constraints affect transition estimates,
- uncertainty affects at least one output,
- evidence exists for action-conditioned transitions,
- no implementation artifact hides task-specific planning scripts.

## Required Additions

Round 03 should add:

- candidate action generation or candidate action intake,
- future rollout over at least one step,
- comparison of candidate futures,
- rejection of unsafe, blocked, invalid, or dominated futures,
- task status evaluation,
- plan revision after changed observation,
- explanation trace for why one future was selected over another.

## Candidate Future Requirements

Each candidate future should include:

- prior state,
- action or action sequence,
- predicted resulting state,
- expected benefits,
- expected costs,
- expected risks,
- constraint violations,
- uncertainty,
- task status,
- explanation trace.

If a future cannot be compared against task goals, it is not useful planning
evidence.

## Required Harness Cases

The Round 03 harness should include:

1. Multiple candidate futures

The model receives or generates at least three candidate actions and ranks or
filters them using state, constraints, costs, risks, and task goals.

2. Unsafe future rejection

At least one candidate must be rejected because it violates a safety or validity
constraint.

3. Blocked future detection

At least one candidate must be marked blocked or infeasible because a
precondition, dependency, or resource is missing.

4. Plan revision

After a new observation changes state or uncertainty, the selected plan must
change in a traceable way.

5. Counterfactual explanation

The result must explain why the selected future is better than rejected
alternatives in model terms, not only natural language preference.

## Baselines

Round 03 should compare against at least one baseline:

- first-action baseline,
- shortest-action baseline,
- lowest-visible-cost baseline,
- ignore-uncertainty baseline,
- ignore-constraints baseline.

The model does not need to beat every baseline in Round 03, but the harness must
record enough information to show whether it did.

## Pass Bar

Round 03 passes only if:

- at least three candidate futures are represented,
- unsafe or invalid futures are rejected,
- blocked futures are distinguished from failed or unsafe futures,
- selected plan changes after relevant new observation,
- comparison uses state, constraints, uncertainty, and task goal,
- evidence is saved,
- critic note states what remains unproven.

## Explicit Non-Goals

Do not claim:

- robust long-horizon planning,
- frontier reasoning,
- general robotics competence,
- full physical problem solving,
- collaboration intelligence,
- broad optimization performance.

Round 03 may demonstrate narrow planning behavior, but not the final model.

## Honest Claim After Round 03

If Round 03 passes, the honest claim is:

The worldmodel can compare candidate futures in a narrow scenario, reject unsafe
or blocked options, and revise a selected plan after new observations.

The honest claim is not:

The worldmodel can solve arbitrary physical or virtual tasks, coordinate
multiple agents, or compete with frontier models.

## Traceability Impact

Round 03 may advance:

- Planning,
- Counterfactual reasoning,
- Success tracking,
- Safety,
- Uncertainty,
- Optimization preparation.

Expected claim strength:

- `demonstrated` for narrow planning,
- possibly `measured` if metrics and baselines are recorded,
- not `robust`,
- not `frontier-comparable`.

## Stop Conditions

Stop and report the gap if:

- only one action is evaluated,
- rejected alternatives are not represented,
- unsafe and blocked states collapse into the same status,
- new observations do not affect the selected plan,
- comparison ignores uncertainty or constraints,
- the harness rewards a scripted answer,
- the round claims more than narrow planning evidence.
