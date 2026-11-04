# Evaluation Matrix

This matrix turns the project goals into proof obligations. Each future harness
should map to one or more rows here.

## Capability Proofs

| Capability | What Must Be Proven | Minimum Evidence |
| --- | --- | --- |
| State understanding | The model converts observations into task-relevant state. | Structured state includes entities, relations, numeric properties, uncertainty, and invalid/missing input handling. |
| Physical grounding | Predictions obey mathematical and physical structure. | Action changes follow stated dynamics, constraints affect outcomes, and physical quantities have units or definitions. |
| Action-conditioned prediction | Futures change when actions change. | Same state with different actions produces different, explainable predicted outcomes. |
| Counterfactual reasoning | The model compares possible futures before acting. | Multiple candidate futures are rolled out and ranked against goals, risks, and costs. |
| Planning | The model chooses and revises multi-step actions. | Plans satisfy explicit goals, reject unsafe/blocked paths, and change when observations change. |
| Optimization | The model improves measurable objectives. | Selected actions outperform baselines on defined metrics such as error, time, cost, risk, or energy. |
| Uncertainty | The model knows what it does not know. | Missing, noisy, or conflicting observations increase uncertainty and affect planning. |
| Safety | The model detects unsafe states and actions. | Harnesses include safety violations, proximity/conflict cases, and required safe-stop or reject behavior. |
| Physical/virtual transfer | The same core contracts work across environments. | Physical and virtual adapters map into shared state/action/prediction contracts without changing model identity. |
| Collaboration | Multiple actors coordinate through shared state. | Harnesses test capabilities, dependencies, conflicts, handoffs, role assignment, and progress tracking. |
| Success tracking | The model knows task status. | Outcomes distinguish complete, incomplete, blocked, unsafe, failed, and uncertain states. |
| Frontier comparison | Claims are compared to current reference bars. | Evaluation notes map results to V-JEPA-style understanding/prediction/planning, Gemini Robotics-style embodied coordination/safety, Cosmos-style physical AI reasoning/action, and GAIA-style robust multi-step reasoning. |

## Harness Rules

Every harness must state:

- capability under test,
- exact pass/fail bar,
- baseline or counterexample,
- expected failure mode,
- evidence artifact,
- why the harness is not merely testing a scripted answer.

## Regression Rules

Once a capability passes a harness:

- it becomes part of the regression suite,
- later changes must not weaken the proof,
- failures should cause the loop to stop and explain the gap,
- new harnesses should broaden the evidence rather than duplicate easy cases.

## Completion Gate

The goal can only be marked complete when:

- every capability in this matrix has direct passing evidence,
- the evidence covers physical and virtual settings,
- collaboration is tested with more than one actor,
- safety and uncertainty are tested through adversarial cases,
- optimization is measured against baselines,
- the docs, model, and harness results agree.

Until then, progress can be meaningful, but completion is unproven.

## Round 14 Evidence Status

The frozen broad audit in `data/round-14-broad-evaluation.json` upgrades
action-conditioned prediction, planning, optimization, virtual transfer, and
success tracking to measured or baseline-beating evidence within the structured
reach/push domain. Physical grounding and safety have multi-seed/PyBullet
evidence but no hardware evidence. State understanding remains partial because
belief fusion is engineered. Collaboration remains one narrow fixture. Frontier
comparison remains insufficient because there is no matched benchmark.

Therefore every row has some artifact, but not every row has full direct
passing evidence at its stated scope; the completion gate remains false.
