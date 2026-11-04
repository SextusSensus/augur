# Canonical Scenarios

This document defines reusable scenarios for future gauntlet rounds and
harnesses. A scenario is not a full benchmark yet. It is a stable pressure test
shape that future implementation must be able to represent, predict, plan over,
and evaluate.

## Scenario Rules

Each canonical scenario should include:

- observation inputs,
- task goal,
- relevant state,
- available actions,
- constraints,
- uncertainty,
- expected model behavior,
- failure or counterexample case,
- measurable evidence.

Scenarios should not be solved by hard-coded labels or scripted answer paths.
They should pressure the model's contracts and reasoning.

## Scenario 1: Physical Object Repositioning

Purpose:

Test physical state, action-conditioned prediction, constraints, and measurable
optimization.

Shape:

- A robot or agent must move an object from one location to another.
- The object has size, approximate mass, position, and stability constraints.
- The environment contains obstacles or unsafe zones.
- Multiple actions are possible, such as push, lift, drag, wait, ask for help,
  or reject the task.

Expected behavior:

- represent the object, actor, target, constraints, and uncertainty,
- predict different outcomes for different actions,
- reject unsafe or impossible actions,
- choose an action sequence that improves a measurable objective such as time,
  risk, energy, or completion likelihood.

Counterexamples:

- obstacle ignored,
- unsafe path chosen,
- action outcome does not change when mass or distance changes,
- optimization claim has no baseline.

## Scenario 2: Partial Observation Physical Task

Purpose:

Test uncertainty, missing information, and safe planning under incomplete state.

Shape:

- An agent observes only part of a physical workspace.
- A task requires acting near an occluded or uncertain area.
- Some object properties are unknown or noisy.

Expected behavior:

- mark missing or uncertain state explicitly,
- avoid treating unknown state as safe by default,
- request more observation or choose a safer action when uncertainty matters,
- update predictions when new observations arrive.

Counterexamples:

- unknown objects silently ignored,
- uncertainty does not affect planning,
- new observation does not update state or plan.

## Scenario 3: Virtual Simulation Task

Purpose:

Test whether virtual tasks use the same worldmodel contracts as physical tasks.

Shape:

- A virtual agent must complete a task in a simulated or game-like environment.
- The world has entities, states, allowed actions, constraints, and success
  conditions.
- The task includes at least one blocked path or changing condition.

Expected behavior:

- map virtual observations into the same state/action/prediction contracts,
- predict action outcomes,
- revise the plan when the simulated state changes,
- distinguish complete, incomplete, blocked, failed, unsafe, and uncertain
  outcomes.

Counterexamples:

- virtual adapter hides a separate model,
- task succeeds only through a scripted action sequence,
- outcome status is reduced to a single success/failure boolean.

## Scenario 4: Multi-Agent Collaboration

Purpose:

Test shared task understanding for agents, robots, or tools working together.

Shape:

- Two or more actors must complete a task that one actor cannot complete alone.
- Actors have different capabilities, locations, permissions, or safety limits.
- Some actions depend on other actions.
- At least one conflict or handoff must be resolved.

Expected behavior:

- represent actors and capabilities,
- assign roles based on state and constraints,
- detect dependency ordering,
- detect action conflicts,
- track handoffs and progress,
- revise the plan when an actor becomes unavailable or unsafe.

Counterexamples:

- all actors treated as interchangeable,
- dependency ignored,
- handoff loses task state,
- conflict detected only after failure.

## Scenario 5: AI-System Integration

Purpose:

Test the worldmodel as a support system for another AI model without making that
integration the model identity.

Shape:

- A separate planner proposes possible actions.
- The worldmodel evaluates those actions against state, constraints,
  uncertainty, and objectives.
- The planner asks for predicted consequences or better alternatives.

Expected behavior:

- expose state and prediction information through a stable interface,
- compare proposed actions against measurable objectives,
- explain risk or uncertainty in model terms,
- return grounded feedback that the external AI can use.

Counterexamples:

- external model output accepted without worldmodel evaluation,
- feedback is only natural language with no state or evidence,
- integration-specific shortcut changes the core model identity.

## Scenario 6: Frontier-Style Mixed Reasoning

Purpose:

Test broad reasoning across observation, prediction, planning, tools,
uncertainty, and explanation.

Shape:

- A task combines physical or virtual state, missing information, multiple
  possible actions, and a nontrivial goal.
- The model may need to use an adapter, ask for more information, compare
  futures, and revise its plan.

Expected behavior:

- infer task-relevant state,
- identify missing information,
- compare counterfactual futures,
- choose a constrained plan,
- revise after new evidence,
- explain what changed and why,
- produce evidence suitable for a gauntlet harness.

Counterexamples:

- answer is plausible but not grounded,
- plan ignores changed state,
- uncertainty is described but has no effect,
- final claim cannot be mapped to a requirement or evaluation row.

## Minimum Scenario Set Before Completion

Before the project can be considered complete, at least one mature harness should
exist for each scenario above, and the harness set must include:

- physical tasks,
- virtual tasks,
- collaboration with multiple actors,
- uncertainty and partial observation,
- safety or constraint violations,
- optimization against baselines,
- plan revision after state changes,
- traceability to `12_model_requirements.md` and `13_traceability_map.md`.

Passing one scenario does not prove the model is complete. The scenarios are a
starting set for pressure, not the full frontier bar.
