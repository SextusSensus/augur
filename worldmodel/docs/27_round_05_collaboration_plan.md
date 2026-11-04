# Round 05 Collaboration Plan

This document previews the fifth implementation round. It should only be used
after the model has evidence for contracts, grounding, narrow planning, and
physical/virtual transfer.

Round 05 introduces collaboration reasoning. The goal is to support shared task
understanding across multiple actors without turning collaboration into a
scripted sequence.

## Round Target

Round 05: Shared Task Understanding For Multiple Actors

Goal:

Add the smallest useful collaboration layer that can represent multiple actors,
their capabilities, dependencies, conflicts, handoffs, progress, and shared
uncertainty through the same worldmodel state.

## Prerequisites

Round 05 may begin only after:

- Round 01 contract evidence exists,
- Round 02 grounding evidence exists,
- Round 03 planning/counterfactual evidence exists,
- Round 04 physical/virtual transfer evidence exists,
- actors and capabilities are representable in state,
- constraints can affect planning,
- blocked and unsafe statuses are distinguishable,
- adapters do not hide model reasoning.

## Required Additions

Round 05 should add:

- actor capability representation,
- actor availability representation,
- dependency representation,
- conflict detection,
- handoff representation,
- shared progress tracking,
- collaboration-specific uncertainty,
- plan revision when an actor becomes unavailable, unsafe, or incapable.

## Collaboration State Requirements

The shared state should include:

- actors,
- actor capabilities,
- actor limits,
- actor locations or relevant context,
- task dependencies,
- action ownership,
- resource ownership,
- handoff state,
- progress markers,
- blocked states,
- unsafe states,
- uncertainty shared across actors.

If each actor has a private disconnected task view, the round does not prove
collaboration.

## Required Harness Cases

The Round 05 harness should include:

1. Capability-aware assignment

The model assigns or recommends roles based on actor capabilities and limits,
not just actor count.

2. Dependency ordering

The model detects that one actor's action depends on another action being
completed first.

3. Conflict detection

The model detects two actors attempting incompatible actions, resource use, or
unsafe simultaneous behavior.

4. Handoff preservation

A task handoff preserves state, progress, uncertainty, and remaining
constraints.

5. Actor failure or unavailability

When an actor becomes unavailable, unsafe, or incapable, the model revises the
plan or marks the task blocked.

## Baselines

Round 05 should compare against at least one baseline:

- all-actors-interchangeable baseline,
- first-available-actor baseline,
- ignore-dependencies baseline,
- ignore-conflicts baseline,
- no-handoff-state baseline.

The harness should record when the worldmodel avoids a failure that the baseline
would make.

## Pass Bar

Round 05 passes only if:

- multiple actors are represented,
- actor capabilities affect assignment or action choice,
- dependencies affect ordering,
- conflicts are detected before or during planning,
- handoffs preserve task state,
- actor failure or unavailability changes the plan or status,
- evidence is saved,
- critic note states what remains unproven.

## Explicit Non-Goals

Do not claim:

- robust swarm intelligence,
- general multi-robot coordination,
- human-level team reasoning,
- frontier collaboration performance,
- deployment readiness,
- universal task allocation.

Round 05 proves narrow shared task understanding, not broad collaborative
intelligence.

## Honest Claim After Round 05

If Round 05 passes, the honest claim is:

The worldmodel can represent multiple actors in shared state, reason about
capabilities, dependencies, conflicts, handoffs, and revise collaboration plans
in narrow tested scenarios.

The honest claim is not:

The model can coordinate arbitrary agents and robots across open-ended physical
or virtual tasks.

## Traceability Impact

Round 05 may advance:

- Collaboration,
- Success tracking,
- Planning,
- Safety,
- Uncertainty,
- Physical/virtual transfer.

Expected claim strength:

- `demonstrated` for narrow collaboration,
- possibly `measured` if collaboration baselines are scored,
- not `robust`,
- not `frontier-comparable`.

## Stop Conditions

Stop and report the gap if:

- actors are treated as interchangeable,
- dependencies do not affect planning,
- conflicts are only detected after failure,
- handoffs lose state,
- actor failure does not change plan or status,
- collaboration is implemented as a fixed script,
- the round claims more than narrow collaboration evidence.
