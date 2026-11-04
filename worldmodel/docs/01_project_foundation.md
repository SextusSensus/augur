# Project Foundation

## What We Are Building

We are building a general worldmodel for physical and virtual task
understanding.

The worldmodel should help an intelligent system understand what state the world
is in, what can change, what actions are available, what might happen next, and
what uncertainty still exists.

The model should be grounded in core mathematics and physics. We want the system
to reason from structure, dynamics, constraints, uncertainty, and optimization,
not only from pattern matching. This grounding is expected to improve both
performance and reliability because the model can use known principles where
they apply instead of rediscovering or guessing everything.

This grounding is not just a research preference. It is a performance strategy.
When the model understands quantities, invariants, constraints, costs, and
dynamics, it can optimize actions against measurable objectives instead of only
choosing actions that sound plausible. That is how we aim for better speed,
resource use, safety, stability, and task success.

This is not limited to one robot, one simulated environment, one task, or one
downstream integration. The model should be shaped around reusable concepts:

- state,
- observation,
- action,
- transition,
- prediction,
- uncertainty,
- constraints,
- task context,
- outcome.

## What The Gauntlet Means Here

The gauntlet is a prompting and harness approach. It is not the project goal.

We use gauntlet-style work to keep the build honest:

- define a concrete capability or bar,
- build the smallest useful piece that moves the worldmodel toward that bar,
- test it through a harness,
- criticize the result,
- improve only what is actually needed.

The harness can prove progress, but it is not a substitute for the model itself.

## Frontier-Level Target

We want this worldmodel to compete with frontier models when reasoning about
physical and virtual tasks. For this project, frontier-level reasoning means the
model can reliably combine:

- state understanding,
- physical and mathematical structure,
- action-conditioned prediction,
- counterfactual comparison,
- multi-step planning,
- uncertainty tracking,
- safety and constraint reasoning,
- success and failure detection,
- collaboration between agents, robots, and tools,
- optimization for performance, reliability, and cost.

The reference bar should stay connected to current top systems in embodied
reasoning and world modeling. Examples of relevant frontier directions include
video/world models that understand, predict, and plan; embodied reasoning models
that perform spatial reasoning and multi-step task planning; and physical AI
systems that combine world modeling, action generation, and safety evaluation.

These references are used to set the bar. They are not the thing being built.

## Reasoning-Only Reference Policy

Recent systems from NVIDIA, Meta, Google DeepMind, and other research groups
often combine physical reasoning with image, video, audio, or world generation.
We study these systems for their reasoning principles, training strategies,
planning methods, action representations, safety mechanisms, and evaluation
methods. We do not inherit their full modality stack as our product scope.

In particular, this project may adapt ideas such as:

- task-relevant latent or structured state,
- action-conditioned prediction,
- temporal and spatial reasoning over state,
- counterfactual rollout and planning,
- causal intervention reasoning,
- uncertainty-aware decision-making,
- physical constraints and safety checks,
- shared representations with embodiment-specific action interfaces,
- learning from interaction and correcting predictions from outcomes.

This project does not require:

- image generation,
- video generation or future-frame synthesis,
- photorealistic world simulation,
- three-dimensional scene generation,
- neural rendering,
- image or video understanding as the model's defining input pathway.

Sensor-processing systems may exist outside the core and supply structured
observations. Visual perception can later be connected through an adapter if a
robot deployment requires it, but visual processing is not the scientific
identity or initial research contribution of this world-action model.

## Physical Task Understanding

For physical tasks, the worldmodel should reason about real-world dynamics:

- object and agent state,
- motion and contact,
- constraints and safety,
- action effects,
- prediction error,
- uncertainty from partial or noisy observation.

This can support robots, embodied agents, physical planning, and real-world task
execution.

Mathematics and physics matter here because physical tasks are constrained by
quantities such as geometry, force, mass, motion, contact, stability, energy,
uncertainty, and cost. These should inform the model's optimization and planning
instead of being treated as afterthoughts.

The same grounding should influence performance evaluation. If a task claims an
optimized result, the docs or harness should be able to say what improved:
prediction error, completion time, action cost, safety margin, energy use,
resource usage, robustness, or another measurable objective.

## Virtual Task Understanding

For virtual tasks, the same kind of model can operate inside simulations, games,
digital twins, planning sandboxes, or other virtual environments.

Virtual use matters because agents can rehearse, coordinate, predict outcomes,
and solve tasks without requiring immediate physical execution.

## Collaboration

A major use case is collaboration between agents, robots, or both.

For collaboration, the worldmodel can provide shared task understanding:

- what objects exist,
- where they are,
- what state they are in,
- who can affect them,
- which actions depend on other actions,
- which actions conflict,
- what changed after an action,
- what remains uncertain or unsafe.

This shared model can help multiple systems coordinate instead of acting from
separate, inconsistent guesses.

## AI Integration

The worldmodel may also be connected to other AI systems. For example, another
model may use it to evaluate possible actions, predict consequences, or ground a
high-level plan in physical or virtual dynamics.

This is one way to use the worldmodel. It does not define what the worldmodel
is.

## Engineering Principle

No slop coding.

Every addition should earn its place by improving one of these:

- the model's ability to represent task reality,
- the model's ability to predict or evaluate outcomes,
- the clarity of the interfaces,
- the strength of verification,
- the ability to support physical, virtual, or collaborative tasks.

## Completion Standard

The project is not complete just because a small demo works. Completion requires
evidence that the model satisfies the full specification.

At minimum, completion evidence must show:

- physical task reasoning works under changing state, uncertainty, and safety
  constraints,
- virtual task reasoning works through the same core concepts,
- the model can compare possible futures before acting,
- the model can plan and revise multi-step tasks,
- collaboration works across multiple agents, robots, or tools,
- optimization improves performance instead of only producing plausible actions,
- failures, blocked states, and unsafe states are detected,
- the verification harnesses directly test the claimed capability.

If any required capability is missing, indirectly tested, or only demonstrated
through a narrow toy case, the goal remains active.
