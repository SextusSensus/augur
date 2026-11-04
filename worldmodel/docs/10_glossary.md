# Glossary

This glossary defines project terms so future implementation stays precise.

## Worldmodel

The system being built. It represents state, predicts change, reasons about
actions and constraints, supports planning, and helps coordinate physical or
virtual tasks.

It is not the gauntlet protocol, a single robot controller, a simulator, or an
adapter for another AI model.

## Gauntlet

The prompting and harness method used to build and test the worldmodel. It sets
a bar, tests against it, criticizes the result, and iterates.

It is evidence discipline, not the product.

## Observation

Raw or semi-structured input about the world. Observations can come from
sensors, simulations, tools, logs, humans, or other AI systems.

Observation is not trusted state until the model interprets it.

## State

The model's current belief about the world. State should include entities,
relations, quantities, constraints, time, actors, and uncertainty.

## Entity

Anything the model can reason about, such as a robot, agent, human, object,
tool, place, virtual resource, or task artifact.

## Relation

A structured connection between entities or concepts. Examples include `at`,
`holding`, `inside`, `depends_on`, `blocked_by`, `owns`, or `near`.

## Action

An intervention that may change the world. An action has an actor, verb, target
or affected entities, parameters, and preconditions.

## Transition

The model's representation of how state changes because of an action, event, or
time step.

## Prediction

A future state estimate produced before action. A prediction must be comparable
against alternatives and later checked against outcomes.

## Outcome

The observed or inferred result after an action or plan. Outcomes connect
prediction to learning and must distinguish complete, incomplete, blocked,
unsafe, failed, and uncertain states.

## Constraint

A rule that limits what is possible, safe, valid, allowed, or desirable.
Constraints must affect prediction and planning.

## Uncertainty

The model's representation of what is missing, noisy, inferred, ambiguous, or
contested. Uncertainty should change planning and confidence.

## Adapter

A boundary layer that maps external systems into or out of worldmodel contracts.
Adapters may be specific to robots, simulators, games, tools, or other AI
systems. They must not define the core model identity.

## Physical Task

A task grounded in real-world dynamics such as geometry, force, mass, motion,
contact, safety, cost, and uncertainty.

## Virtual Task

A task in a simulated, digital, game, tool, or planning environment. Virtual
tasks still use the same core model concepts.

## Collaboration

Shared task reasoning across multiple agents, robots, tools, or humans.
Collaboration requires shared state, actor capabilities, dependencies,
conflicts, handoffs, and progress tracking.

## Frontier Bar

The external capability standard we use to keep ambition high. It is informed
by current embodied reasoning, physical AI, worldmodel, and robust reasoning
systems.

It is not a claim that the current project already matches those systems.

## Completion

Completion means direct evidence proves the model satisfies the full project
specification. A small demo, single harness pass, or docs-only foundation does
not count as completion.
