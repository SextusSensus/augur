# Core Contracts

This document defines the stable concepts future implementation must respect.
The exact programming language or data structure can change, but these contracts
should remain recognizable.

## Contract Principles

- Contracts must be general enough for physical tasks, virtual tasks, and
  collaboration.
- Contracts must be explicit enough to test.
- Contracts must carry uncertainty when information is missing, noisy, inferred,
  or contested.
- Contracts must not hide task-specific logic behind general names.
- Contracts must preserve the difference between the worldmodel and adapters
  that feed or consume it.

## Observation

An `Observation` is raw or semi-structured input about the world.

It may come from:

- sensors,
- simulation,
- logs,
- another AI system,
- human instruction,
- tool output.

It must preserve:

- source,
- timestamp or ordering,
- observed entities,
- observed quantities,
- confidence or uncertainty,
- missing fields,
- adapter metadata.

It must not pretend raw input is already trusted state.

## State

A `State` is the model's current belief about the world.

It must represent:

- entities,
- properties,
- relations,
- quantities,
- constraints,
- actors,
- time,
- uncertainty.

For physical tasks, state should support quantities such as position, velocity,
mass, force, geometry, contact, stability, cost, and safety margins.

For virtual tasks, state should support simulated objects, rules, permissions,
resources, tool states, and progress.

State must not be a loose dump of whatever an adapter produced.

## Entity

An `Entity` is anything the model may reason about.

Examples:

- robot,
- agent,
- human,
- object,
- tool,
- surface,
- room,
- virtual resource,
- task artifact.

Entities must expose relevant capabilities, constraints, and observable
properties. They should not assume every actor can do every action.

## Action

An `Action` is an intervention that may change the world.

It must include:

- actor,
- verb,
- target or affected entities,
- parameters,
- preconditions,
- expected cost or risk when known.

Physical actions may include force, trajectory, duration, grasp, push, move,
stop, or inspect.

Virtual actions may include create, modify, execute, transfer, query, reserve,
or validate.

Actions must be action-conditioned: changing the action must be able to change
the predicted future.

## Transition

A `Transition` is the model's prediction of how state changes.

It must include:

- prior state,
- action or event,
- predicted next state,
- changed entities and quantities,
- confidence,
- uncertainty changes,
- violated constraints,
- explanation or trace.

Transitions should be grounded in mathematics and physics when physical
quantities are involved.

## Constraint

A `Constraint` limits what is safe, valid, possible, or allowed.

Examples:

- collision limits,
- human proximity limits,
- mass or force limits,
- task ordering,
- permissions,
- resource exclusivity,
- dependency rules,
- safety stops.

Constraints must affect planning and prediction, not only appear as text.

## Task

A `Task` describes a desired world outcome.

It must include:

- goal state or target condition,
- success criteria,
- failure criteria,
- safety criteria,
- optional cost or performance objective,
- relevant actors and resources.

The model must be able to say whether a task is complete, incomplete, blocked,
unsafe, failed, or uncertain.

## Prediction

A `Prediction` is a future state estimate produced before acting.

It must include:

- predicted state,
- confidence,
- uncertainty,
- expected benefits,
- expected risks,
- constraint violations,
- cost estimate,
- explanation or trace.

Prediction is not useful unless it can be compared against alternatives and
later checked against observed outcomes.

## Outcome

An `Outcome` is what happened or what the model believes happened after an
action or plan.

It must include:

- actual or inferred resulting state,
- task status,
- prediction error,
- safety status,
- uncertainty,
- lessons for future prediction.

Outcomes are the bridge between prediction and learning.

## Adapter

An `Adapter` maps external systems into or out of the worldmodel contracts.

Examples:

- robot sensor adapter,
- simulator adapter,
- game environment adapter,
- AI model integration adapter,
- tool-use adapter.

Adapters may be environment-specific. The core model identity must not be.

## First Implementation Gate

Before model logic grows, the first implementation must prove:

- contracts can serialize and deserialize,
- invalid observations are rejected or marked uncertain,
- physical and virtual examples map into the same contract family,
- actions with different parameters produce different transition records,
- task status can represent complete, incomplete, blocked, unsafe, failed, and
  uncertain.

If these are not true, later reasoning claims will rest on weak ground.
