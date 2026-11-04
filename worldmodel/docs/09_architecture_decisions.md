# Architecture Decisions

This file records project decisions that should not be casually reversed during
implementation.

## ADR-001: Contracts Before Model Logic

Status: accepted

Decision:

The first implementation round must build and verify the core contracts before
adding physics dynamics, planners, adapters, learned models, or frontier-style
benchmark claims.

Reason:

The worldmodel is meant to work across physical tasks, virtual tasks,
collaboration, and possible AI-system integration. If the contracts are weak or
task-specific, later reasoning layers will inherit that weakness. Stable
contracts make it possible to test whether future model behavior is real rather
than hidden inside adapters or scripted demos.

Consequences:

- Round 1 implementation is limited to contracts and contract harnesses.
- Model intelligence starts only after contract evidence exists.
- Adapters are not allowed to define the model identity.
- Physics and planning work must pass through the same contract family.

Rejected alternatives:

- Build a toy planner first and infer contracts later.
- Build separate physical and virtual models behind shared names.
- Start with AI integration as the defining interface.
- Treat gauntlet harnesses as the product.

## ADR-002: Mathematics And Physics Are First-Class

Status: accepted

Decision:

Physical reasoning must be grounded in mathematics and physics whenever physical
quantities are involved.

Reason:

The project aims for strong optimization, performance, and reliability. That
requires explicit quantities, constraints, costs, uncertainty, and dynamics
rather than only language-like labels.

The practical reason is that optimization needs something real to optimize.
Core mathematics and physics give the model measurable structure: state
variables, relationships, conservation or stability assumptions, costs, risks,
and error terms. Without that structure, performance claims become storytelling
instead of evidence.

Consequences:

- Physical quantities need definitions, units, or documented meaning.
- Optimization must measure outcomes such as error, cost, risk, time, or energy.
- Safety constraints must affect prediction and planning.
- Physics-looking constants without purpose should be rejected.
- Performance claims must be tied to measurable objectives and baselines.

Rejected alternatives:

- Use physical-sounding names without physical behavior.
- Optimize only for plausible-looking actions.
- Skip uncertainty because a simple example does not need it.

## ADR-003: Gauntlet Is Method, Not Product

Status: accepted

Decision:

The gauntlet approach is the prompt-and-harness method used to build and verify
the worldmodel. It is not what we are building.

Reason:

The project goal is the worldmodel itself: task understanding, prediction,
planning, coordination, and optimization. The gauntlet is useful only because it
keeps implementation honest.

Consequences:

- Harnesses must map to model capabilities.
- A harness pass is evidence, not the destination.
- Completion requires model capability evidence, not a long list of rounds.

Rejected alternatives:

- Define progress by number of gauntlet rounds.
- Treat a passing test as sufficient even when it does not prove the capability.
- Add harnesses that do not pressure the model.

## ADR-004: Python For Round 1 Contracts

Status: accepted

Decision:

Round 1 contract implementation should use Python unless the user explicitly
redirects implementation to another runtime before coding restarts.

Reason:

The first implementation plan already names `worldmodel/src/contracts.py` and
`worldmodel/experiments/01_contracts_harness.py`. Python is a good fit for the
first slice because it supports fast contract modeling, validation, JSON
evidence artifacts, and simple harness execution without introducing frontend,
service, or deployment concerns.

Consequences:

- Round 1 expected source files remain Python files.
- Harness evidence should be runnable from the local Python environment.
- Runtime choice does not define the model identity.
- Later adapters or integrations may use other languages if they preserve the
  same contracts and evidence rules.

Rejected alternatives:

- Leave the Round 1 runtime ambiguous until implementation starts.
- Begin with a service/API runtime before contracts are proven.
- Treat the programming language as part of the model identity.

## ADR-005: Adopt Frontier Reasoning Principles Without Visual Generation

Status: accepted

Decision:

The project will study newly released world models and embodied-reasoning
systems for transferable reasoning approaches. It will not reproduce their
image-generation, video-generation, future-frame-synthesis, photorealistic
simulation, or neural-rendering components unless a later experiment proves
one is necessary to a stated robotics requirement.

The core model should operate on task-relevant structured or latent state and
action trajectories. Perception modules may translate sensor data into that
state, but visual processing is outside the initial core.

Reason:

Systems such as NVIDIA Cosmos, Meta V-JEPA 2, and Google DeepMind Gemini
Robotics-ER connect world understanding with prediction, planning, action, and
safety. Their most relevant lesson for this project is the reasoning loop, not
the choice to represent or generate the world as pixels. Predicting
decision-relevant physical state can be more direct, measurable, and suitable
for real-time robot control than generating photorealistic observations.

Consequences:

- Reference reviews must separate reasoning contributions from modality and
  generation machinery.
- The shared state contract must not depend on pixels, images, or video tokens.
- Core benchmarks must be passable from simulator state or structured sensor
  estimates without a visual encoder.
- Action-conditioned dynamics, causal effects, uncertainty, planning, safety,
  and action selection remain first-class research targets.
- A future camera, depth, tactile, audio, or language front end must connect
  through an explicit observation adapter and be evaluated separately.
- We must not claim the data scale or visual understanding of the referenced
  systems when those capabilities are not implemented.

Rejected alternatives:

- Treat world modeling as synonymous with video generation.
- Copy a full multimodal architecture when only its reasoning mechanism is
  relevant.
- Make image processing mandatory for the first model and benchmark.
- Describe structured dynamics prediction as visual world generation.

## ADR-006: Self-Service Training Through Versioned Contracts and Recipes

Status: accepted

Decision:

The project will be designed so standard external users can train an adapter,
fine-tune a supported model, or run an approved from-scratch recipe without
modifying model, mathematics, physics, optimizer, planner, or evaluation code.

All user-facing training paths must resolve to versioned contracts,
configurations, recipes, datasets, evaluations, and export packages. A future
graphical interface, command-line interface, and API must use the same training
engine.

Reason:

Robotics organizations should be able to contribute their own embodiment and
task experience without becoming experts in the internal research code. Shared
contracts and converters also make independently collected open robotics data
more interoperable and reproducible.

Consequences:

- Dataset, embodiment, task, model, recipe, and export schemas are public
  product interfaces.
- Local/private adapter training is a first-class deployment path.
- Automatic validation must detect unit, frame, timing, leakage, provenance,
  and action-coverage problems before training.
- Training completion must remain distinct from evaluation or deployment
  acceptance.
- Advanced users may extend supported interfaces, but ordinary users should not
  need source-code changes.
- Users remain responsible for verifying the physical meaning of their robot,
  data, goals, and safety envelope.

Rejected alternatives:

- Require each robotics company to fork and rewrite the training code.
- Create a graphical interface backed by hidden, non-reproducible settings.
- Accept arbitrary datasets without canonical semantics or quality gates.
- Automatically deploy a model to hardware because its training run completed.
