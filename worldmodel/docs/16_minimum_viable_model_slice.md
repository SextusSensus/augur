# Minimum Viable Model Slice

This document defines the smallest implementation slice that can honestly start
the worldmodel without pretending to solve the whole project.

The first slice is not frontier reasoning. It is not a planner. It is not a
physics engine. It is the minimum structure needed so later reasoning,
prediction, optimization, and collaboration can be built on stable ground.

## Slice Name

Round 1: Contracted World State

## Purpose

Prove that the project can represent worldmodel inputs and outputs through one
shared contract family across physical, virtual, and collaborative settings.

This slice should answer:

- Can we represent observations without trusting them as final state?
- Can we represent task-relevant state explicitly?
- Can we represent actions as interventions?
- Can we represent predicted transitions?
- Can we represent constraints, uncertainty, and outcomes?
- Can physical and virtual tasks use the same model identity?

## What This Slice Must Include

Round 1 must include:

- core contracts from `05_core_contracts.md`,
- validation rules for required fields,
- serialization and deserialization,
- status values for task and outcome state,
- examples for physical and virtual tasks,
- invalid-observation handling,
- action-conditioned transition records,
- a contract harness,
- evidence artifact,
- round note explaining what was proven.

## What This Slice Must Not Include

Round 1 must not include:

- learned models,
- neural network training,
- physics simulation,
- robot control,
- environment adapters,
- AI-model integration adapters,
- multi-step planners,
- frontier benchmark claims,
- optimization claims beyond representation of objectives.

The model may represent an objective in this slice, but it cannot claim to
optimize until a later harness compares decisions against baselines.

## Capability Boundary

After this slice, the honest claim should be:

The project has contract-level worldmodel foundations that can represent
physical and virtual task state, actions, transitions, constraints, uncertainty,
and outcomes.

The honest claim should not be:

The project has a working physical intelligence model, planner, optimizer, or
frontier-reasoning system.

## Required Evidence

The slice must produce direct evidence that:

- every required contract exists,
- required fields are validated,
- invalid observations are rejected or marked uncertain,
- physical examples and virtual examples use the same contract family,
- task status supports complete, incomplete, blocked, unsafe, failed, and
  uncertain,
- action parameters are preserved in transition records,
- serialization round trips preserve required information,
- no task-specific model logic is hidden in the contracts.

## Unlock Criteria For The Next Slice

Only after this slice passes should the project move to mathematical and
physical reasoning.

The next slice may begin when:

- contract evidence is present,
- the harness passes,
- the round note records limitations,
- `13_traceability_map.md` can mark foundation items as `contract-ready`,
- no implementation artifact contradicts the docs.

## Why This Slice Matters

Frontier-level reasoning will require planning, prediction, uncertainty,
optimization, physical grounding, virtual transfer, and collaboration. All of
those depend on one thing first: a coherent representation of the world.

If the representation is weak, the model will become a pile of clever demos. If
the representation is strong, later gauntlet rounds can attack real capability
instead of chasing moving definitions.
