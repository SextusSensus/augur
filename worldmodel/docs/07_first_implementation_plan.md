# First Implementation Plan

This plan defines the first coding round when implementation restarts. It is
intentionally narrow: prove the contracts before building model intelligence on
top of them.

## Round 1 Target

Implement the core contracts from `05_core_contracts.md` and prove they can
represent both a physical task and a virtual task without changing the model
identity.

This round does not build the full worldmodel. It builds the floor the
worldmodel will stand on.

## Files To Add

Expected source files:

- `worldmodel/src/contracts.py`
- `worldmodel/src/__init__.py`

Expected harness files:

- `worldmodel/experiments/01_contracts_harness.py`

Expected evidence files:

- `worldmodel/data/round-01-contracts.json`
- `worldmodel/docs/rounds/01_contracts.md`

## Required Contracts

Round 1 should implement:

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
- `Outcome`,
- `Adapter`.

## Required Status Values

Task and outcome status must support:

- `complete`,
- `incomplete`,
- `blocked`,
- `unsafe`,
- `failed`,
- `uncertain`.

## Required Harness Cases

The harness must include at least:

1. Physical case

A robot, an object, numeric physical properties, a safety constraint, and an
action request with parameters.

2. Virtual case

A virtual agent, a virtual resource or artifact, a permission or dependency
constraint, and an action request with parameters.

3. Invalid observation case

An observation with missing or malformed fields that is rejected or marked
uncertain instead of silently accepted as trusted state.

4. Serialization case

Every core contract can serialize and deserialize without losing required
fields.

5. Action-conditioning case

Two actions with different parameters produce distinguishable transition
records.

## Pass Bar

Round 1 passes only if:

- all required contracts exist,
- physical and virtual cases use the same contract family,
- invalid input is not silently trusted,
- serialization preserves required fields,
- action parameters are represented in transition records,
- task status supports all required values,
- no task-specific model logic is introduced.

## Explicit Non-Goals

Do not implement:

- physics dynamics,
- planners,
- learned models,
- robot adapters,
- simulator adapters,
- AI integration adapters,
- frontier benchmark claims.

Those belong to later rounds.

## Critic Questions

Before accepting Round 1, ask:

- Can these contracts represent both physical and virtual tasks?
- Did we accidentally bake in one robot, one simulator, or one use case?
- Are uncertainty and invalid input first-class?
- Does the harness test failure cases?
- Is there any model logic pretending to be a contract?

If the answer to any of these is weak, Round 1 fails.
