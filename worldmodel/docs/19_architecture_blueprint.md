# Architecture Blueprint

This document describes the intended system shape for the worldmodel. It is not
an implementation plan by itself. It shows how future implementation should be
organized so the model can grow without losing its identity.

## Core Idea

The worldmodel should sit between raw environment inputs and task decisions.

It should transform observations into state, predict how actions may change that
state, compare possible futures, and report outcomes with uncertainty and
evidence.

## Layered Shape

```text
External world / virtual environment / AI system
        |
        v
Adapters
        |
        v
Observations
        |
        v
State Builder
        |
        v
World State
        |
        +--> Constraint Evaluator
        |
        +--> Transition / Prediction Engine
        |
        +--> Uncertainty Tracker
        |
        v
Candidate Futures
        |
        v
Planner / Optimizer
        |
        v
Action Recommendation
        |
        v
Outcome Tracking
        |
        v
Evidence / Learning Signal
```

Not every layer is implemented in Round 1. Round 1 only builds the contracts
needed for these layers to communicate.

## Layer Responsibilities

### Adapters

Adapters translate external systems into worldmodel contracts.

They may read from:

- robot sensors,
- simulators,
- game environments,
- logs,
- tools,
- other AI systems,
- human instructions.

Adapters must not hide core reasoning. Their job is translation, not model
identity.

### Observation Layer

The observation layer preserves raw or semi-structured input.

It must keep:

- source,
- time or ordering,
- observed entities,
- observed quantities,
- confidence,
- missing information,
- adapter metadata.

Observation is not trusted state.

### State Builder

The state builder converts observations into the model's current belief about
the world.

It should:

- merge compatible observations,
- mark conflicts,
- preserve uncertainty,
- reject or quarantine malformed inputs,
- produce explicit entities, relations, quantities, constraints, actors, and
  time.

### Constraint Evaluator

The constraint evaluator determines what is safe, valid, possible, or allowed.

It should handle:

- physical constraints,
- safety limits,
- permissions,
- task dependencies,
- resource conflicts,
- actor capability limits.

Constraints must affect prediction and planning.

### Transition / Prediction Engine

The transition engine predicts how actions or events may change state.

It should eventually support:

- action-conditioned futures,
- physical or mathematical dynamics,
- virtual environment rules,
- uncertainty propagation,
- explanation traces,
- prediction error measurement.

Round 1 may only represent transitions. It must not pretend to implement
full predictive intelligence.

### Uncertainty Tracker

The uncertainty tracker records what is unknown, noisy, inferred, conflicting,
or unstable.

It should affect:

- prediction confidence,
- safety decisions,
- plan selection,
- request-for-more-information behavior,
- outcome interpretation.

Uncertainty is not decoration.

### Planner / Optimizer

The planner/optimizer compares possible futures against task goals,
constraints, risks, and costs.

It should eventually:

- generate or evaluate candidate actions,
- reject unsafe futures,
- compare counterfactuals,
- choose actions against measurable objectives,
- revise plans after new observations,
- compare results to baselines.

Optimization claims require evidence from `15_metrics_and_baselines.md`.

### Outcome Tracker

The outcome tracker compares predicted futures with observed results.

It should record:

- task status,
- resulting state,
- prediction error,
- safety status,
- remaining uncertainty,
- lessons for future prediction.

Outcome tracking is how the project avoids one-way planning with no feedback.

### Evidence Layer

The evidence layer records what was proven.

It should connect:

- implementation artifacts,
- harnesses,
- scenario traces,
- metrics,
- baselines,
- critic notes,
- traceability status.

Evidence must follow `17_evidence_ledger.md`.

## Ownership Boundaries

| Concern | Owned By | Must Not Be Hidden In |
| --- | --- | --- |
| external parsing | adapters | core model logic |
| current world belief | state builder / state contracts | raw observations |
| safety and validity | constraint evaluator | final text explanation only |
| future prediction | transition / prediction engine | adapter shortcuts |
| unknown or noisy information | uncertainty tracker | ignored defaults |
| action choice | planner / optimizer | hard-coded scenario scripts |
| performance proof | metrics and evidence layer | vibes or demos |

## Development Sequence

1. Contracts.
2. State validation.
3. Constraint representation.
4. Transition representation.
5. Basic deterministic prediction.
6. Uncertainty-aware prediction.
7. Planning over candidate futures.
8. Optimization against baselines.
9. Physical/virtual adapter proof.
10. Collaboration reasoning.
11. Frontier-style evaluation.

This sequence can be refined, but later layers should not claim success before
their prerequisites have evidence.

## Architecture Invariants

- The model identity lives in shared contracts and reasoning layers, not in any
  one adapter.
- Physical and virtual tasks must pass through the same core concepts.
- Mathematics and physics must affect state, prediction, constraints, or
  evaluation when physical quantities matter.
- Uncertainty must be represented and allowed to change decisions.
- Optimization must be measurable.
- Frontier comparison requires broad evidence, not a single impressive demo.
