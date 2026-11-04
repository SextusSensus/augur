# Build Roadmap

This roadmap keeps the project pointed at the actual build target: a general
worldmodel for physical and virtual task understanding, prediction, planning,
coordination, and optimization.

The gauntlet approach is the working method. It is used to pressure-test each
phase, not to define the product.

## Phase 0: Specification Lock

Goal:

- keep the model identity clear,
- define reusable primitives,
- define what evidence counts,
- prevent broad, untested implementation work.

Artifacts:

- README,
- project foundation,
- build roadmap.

Evidence:

- docs clearly separate the worldmodel from the gauntlet method,
- docs define physical, virtual, collaborative, optimization, and completion
  requirements.

Slop to avoid:

- writing code before the target contracts are clear,
- treating a harness as the thing being built,
- claiming frontier-level progress from a narrow demo.

## Phase 1: Core Contracts

Goal:

- define the stable interfaces that all future model work must pass through.

Expected primitives:

- `Observation`,
- `State`,
- `Entity`,
- `Relation`,
- `Action`,
- `Transition`,
- `Constraint`,
- `Task`,
- `Prediction`,
- `Uncertainty`,
- `Outcome`.

Evidence:

- contracts can represent physical tasks, virtual tasks, and collaboration tasks,
- contracts are not tied to one robot, one simulation, or one downstream AI use
  case,
- tests prove round-trip serialization and invalid input handling.

Slop to avoid:

- task-specific interfaces pretending to be general,
- vague dictionaries where a stable contract is needed,
- overengineering abstractions before there is a verified need.

## Phase 2: Mathematical And Physical Core

Goal:

- ground prediction and optimization in mathematics and physics.

Expected capabilities:

- numeric state,
- time and dynamics,
- geometry and spatial relations,
- force/mass/motion/contact basics,
- uncertainty propagation,
- cost and objective functions,
- safety constraints.

Evidence:

- action-conditioned predictions change when action parameters change,
- physical constraints affect planning,
- uncertainty changes with missing/noisy state,
- optimization selects better actions than simple heuristics.

Slop to avoid:

- hard-coded answers to harness scenarios,
- physics-looking constants with no stated meaning,
- optimization that only ranks strings instead of measurable outcomes.

## Phase 3: Planning And Counterfactual Reasoning

Goal:

- let the model compare possible futures before acting.

Expected capabilities:

- rollout,
- counterfactual comparison,
- multi-step planning,
- plan revision after new observations,
- success, failure, blocked, unsafe, and uncertain outcome states.

Evidence:

- the model chooses among multiple plausible plans,
- the chosen plan changes when the world state changes,
- unsafe or blocked futures are rejected before execution,
- outcomes are tracked against explicit task goals.

Slop to avoid:

- one-step demos presented as planning,
- plans that ignore new observations,
- success checks that only inspect whether an action was emitted.

## Phase 4: Physical And Virtual Transfer

Goal:

- prove that the same core model concepts work in physical and virtual task
  settings.

Expected capabilities:

- physical adapters,
- virtual adapters,
- shared state/action/prediction contracts,
- environment-specific observation mapping without changing the model identity.

Evidence:

- the same task can be represented in physical and virtual form,
- predictions and outcomes are comparable across adapters,
- adapter differences are explicit and tested.

Slop to avoid:

- separate models hidden behind a shared name,
- virtual-only shortcuts that cannot map to physical constraints,
- physical-only assumptions that make virtual collaboration impossible.

## Phase 5: Collaboration

Goal:

- support shared task understanding across multiple agents, robots, tools, or
  humans.

Expected capabilities:

- actor capabilities,
- shared state,
- dependencies,
- conflicts,
- handoffs,
- role assignment,
- progress tracking,
- safety ownership.

Evidence:

- multiple actors coordinate through the same world state,
- the model detects action conflicts and dependencies,
- the plan changes when an actor becomes unavailable or unsafe,
- task progress remains coherent after handoffs.

Slop to avoid:

- scripted collaboration sequences,
- assuming every actor can do every action,
- ignoring ownership, permissions, or safety responsibility.

## Phase 6: Frontier-Style Evaluation

Goal:

- compare the model against frontier-style reasoning expectations.

Expected evidence:

- broad gauntlet harnesses across physical, virtual, collaborative, and uncertain
  tasks,
- adversarial cases that test failure detection,
- performance and optimization metrics,
- regression tests that prevent fake progress,
- documented comparison to current top reference capabilities.

Completion condition:

- every required capability from the foundation document is directly tested,
- every test has meaningful pass/fail criteria,
- the model satisfies the criteria without task-specific cheating,
- the evidence is strong enough to support the claim that the model meets the
  project specification.

Until then, the goal remains active.
