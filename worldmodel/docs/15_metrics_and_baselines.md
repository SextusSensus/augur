# Metrics And Baselines

This document defines how the project should measure optimization,
performance, and reasoning quality. It exists to prevent vague claims like
"better", "smarter", or "more optimal" without evidence.

## Measurement Principle

Every performance claim must name:

- the objective being optimized,
- the measurement unit or scoring rule,
- the baseline being compared against,
- the scenario or harness where the result was measured,
- the evidence artifact that records the result.

If any of these are missing, the claim is not accepted.

## Baseline Types

Future harnesses should compare the worldmodel against one or more baselines.

### Naive Baseline

A simple rule that does not use world modeling.

Examples:

- choose the shortest path without checking safety,
- choose the first available action,
- assume unknown state is safe,
- ignore actor capability differences.

Purpose:

Proves the model is doing more than picking a default.

### Heuristic Baseline

A hand-written rule that uses limited task knowledge.

Examples:

- avoid marked unsafe zones,
- choose the lowest-cost visible action,
- assign the nearest actor to the next task,
- request more information when uncertainty exceeds a fixed threshold.

Purpose:

Proves the model improves beyond simple domain heuristics.

### Oracle Or Reference Baseline

A stronger comparison, when available.

Examples:

- known optimal plan in a small scenario,
- simulator ground truth,
- human-authored expected solution,
- reference frontier-model result,
- exhaustive search on a tiny problem.

Purpose:

Shows how close the model is to a high-quality or best-known answer.

## Metric Families

### Prediction Metrics

Used when the model predicts future state.

Possible metrics:

- state error,
- position error,
- timing error,
- event prediction accuracy,
- transition validity,
- uncertainty calibration,
- constraint violation rate.

Required evidence:

- predicted state,
- observed or expected state,
- error calculation,
- explanation of uncertainty.

### Planning Metrics

Used when the model chooses or revises actions.

Possible metrics:

- task completion rate,
- plan validity,
- number of unsafe actions rejected,
- number of blocked paths avoided,
- recovery success after new observations,
- planning cost,
- plan length,
- dependency satisfaction.

Required evidence:

- candidate actions or plans,
- selected plan,
- rejected alternatives,
- constraints considered,
- outcome status.

### Optimization Metrics

Used when the model claims better performance.

Possible metrics:

- lower cost,
- lower risk,
- lower energy or resource use,
- shorter completion time,
- higher success probability,
- better safety margin,
- lower prediction error,
- better coordination efficiency.

Required evidence:

- objective function or scoring rule,
- baseline score,
- model score,
- scenario conditions,
- reason the comparison is fair.

### Collaboration Metrics

Used when multiple actors coordinate.

Possible metrics:

- conflict detection rate,
- dependency ordering accuracy,
- handoff success,
- actor capability match,
- idle time reduction,
- shared-state consistency,
- recovery after actor failure.

Required evidence:

- actor list and capabilities,
- shared state,
- dependency graph or equivalent representation,
- planned handoffs,
- progress trace.

### Safety Metrics

Used when constraints, harm, or unsafe states matter.

Possible metrics:

- unsafe-action rejection rate,
- false safe rate,
- safe-stop correctness,
- proximity violation count,
- constraint violation count,
- recovery from unsafe state.

Required evidence:

- stated safety constraint,
- detected unsafe condition,
- action taken or rejected,
- outcome trace.

## Claim Strength Levels

Use these levels to describe evidence honestly.

| Level | Meaning |
| --- | --- |
| `described` | The behavior is documented but not implemented. |
| `represented` | Contracts can express the behavior. |
| `demonstrated` | A narrow scenario works. |
| `measured` | A harness records objective results. |
| `baseline-beating` | The model outperforms at least one stated baseline. |
| `robust` | The result holds across scenario variations and negative cases. |
| `frontier-comparable` | The evidence is broad enough to compare against current reference-bar expectations. |

The project should avoid using a stronger level than the evidence supports.

## Minimum Bar For Optimization Claims

An optimization claim requires at least:

- one stated objective,
- one baseline,
- one scenario,
- one measured model result,
- one explanation of why the selected action is better,
- one failure or counterexample case.

If the model only says that an action is better, the claim remains `described`.

## Minimum Bar For Frontier Comparison

A frontier-comparison claim requires:

- multiple scenario families,
- physical and virtual coverage,
- uncertainty and safety adversarial cases,
- multi-step planning,
- collaboration cases,
- baseline comparisons,
- source-refresh against `11_source_provenance.md`,
- traceability to `12_model_requirements.md` and `13_traceability_map.md`.

No single demo can establish frontier comparability.
