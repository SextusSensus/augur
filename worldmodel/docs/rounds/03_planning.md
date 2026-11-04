# Round 03: Candidate Futures and Plan Revision

## Acceptance Summary

- **Round:** 03
- **Status:** PASS
- **Date:** 2026-08-08
- **Harness command:** `python worldmodel/experiments/03_planning_harness.py`
- **Evidence artifact:** `worldmodel/data/round-03-planning.json`
- **Claim strength:** `measured` in a narrow one-step scenario
- **Accepted boundary:** Candidate-future comparison and traceable replanning

## Capability Target

Compare multiple grounded action futures, reject unsafe and blocked candidates
for different reasons, calculate task-aware scores, and revise the selected
action after relevant state uncertainty changes.

## Implementation Artifacts

- `worldmodel/src/planning.py`
- `worldmodel/src/__init__.py`
- `worldmodel/experiments/03_planning_harness.py`

The implementation adds:

- `CandidateFuture` records,
- viable, unsafe, blocked, invalid, and dominated dispositions,
- a declared scalar score over goal distance, cost, risk, and uncertainty,
- typed goal-position and tolerance validation,
- capability-precondition checks,
- Pareto-style dominance filtering,
- explicit task completion and no-selectable outcomes,
- previous-versus-current plan revision traces.

## Decision Rule

For each viable candidate, the current planner calculates:

\[
J(a)=d_g + c(a) + 2r(a) + 2(1-\gamma(a))
+ \mathbb{1}_{\mathrm{uncertain}}(a),
\]

where \(d_g\) is predicted distance to the typed goal, \(c\) is declared action
cost, \(r\) is declared risk, and \(\gamma\) is transition confidence. The
planner selects the non-dominated viable candidate with minimum \(J\).

Unsafe and blocked candidates are not assigned a selectable score. The weights
are explicit configuration, not learned values.

## Harness Results

| Check | Result |
| --- | --- |
| five candidate futures are evaluated | PASS |
| unsafe and blocked futures have distinct rejection states | PASS |
| a costlier equivalent future is marked dominated | PASS |
| scoring uses goal, cost, risk, confidence, and uncertainty status | PASS |
| counterfactual traces preserve reasons and scores | PASS |
| selection changes after uncertainty changes | PASS |
| completion and no-selectable outcomes are explicit | PASS |
| invalid goals and fewer than three candidates are rejected | PASS |
| declared one-step baselines are recorded | PASS |

Six harness groups passed and none failed. Rounds 01 and 02 remained green in
the final regression.

## Plan Revision Result

With precise state, the planner selected `preferred-progress`, which moved the
object farther toward its goal while remaining outside the forbidden region.

After a new state reported 0.35 m position uncertainty, that candidate's
confidence region overlapped the forbidden region. Its task status became
`uncertain`, its score increased, and the planner selected `short-safe`.

```text
preferred-progress -> short-safe
selection_changed = true
```

The action list and scoring rule were unchanged. Only the current belief state
changed.

## Baseline Result

| Method | Result |
| --- | --- |
| first-action baseline | selected an unsafe candidate |
| lowest raw-cost baseline | selected an unsafe candidate |
| lowest-cost viable baseline | score 0.82 |
| candidate planner | safe selection with score 0.65 |

This is a constructed one-step comparison. It supports a narrow measured claim,
not general optimization performance.

## Negative and Counterexample Cases

- A candidate entering the forbidden box is `rejected_unsafe`.
- A candidate requiring an unavailable `lift` capability is
  `rejected_blocked`.
- A higher-cost, higher-risk candidate with the same predicted task state is
  `dominated`.
- An untyped task goal is rejected.
- A candidate set smaller than three is rejected.
- When only unsafe and blocked candidates remain, no action is selected and the
  decision reports `unsafe` rather than pretending to make progress.

## Critic Review

### What passed

- Alternative futures are represented and retained, not discarded after
  selecting an answer.
- Rejection types are semantically distinct.
- Selection is derived from grounded transition outputs and an inspectable
  objective.
- Uncertainty changes the choice.
- The trace explains the numerical and constraint reasons for each outcome.

### Remaining weaknesses

- Candidates are supplied by the caller; the model does not generate actions.
- Every future is one step long.
- The scoring weights are hand-selected and not calibrated to a deployment.
- Expected action cost and risk are supplied rather than predicted.
- Capability preconditions use a small explicit string convention.
- The dominance comparison assumes four fixed scalar objectives.
- Plan revision is demonstrated in one constructed scenario only.
- There is no learned value function, policy, dynamics, search tree, or model
  predictive control loop.

## What This Proves

The worldmodel can compare multiple one-step grounded futures, keep unsafe,
blocked, invalid, dominated, and viable outcomes distinct, select using a
declared objective, and revise the selection after meaningful uncertainty
changes.

## What This Does Not Prove

Round 03 does not prove:

- action generation,
- robust multi-step or long-horizon planning,
- learned policy or value estimation,
- general task optimization,
- real robot planning or execution,
- cross-environment transfer,
- collaboration or frontier comparability.

## Next Required Proof

Round 04 must implement minimal physical and virtual adapters, translate both
into the shared contracts, translate selected action intent back to each
environment, and demonstrate that adapter-specific code does not contain hidden
planning or transition logic.

