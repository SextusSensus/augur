# Ready To Code Checklist

This checklist records the gate used when implementation restarted. It protects
the project from retroactively weakening the first slice.

Round 01 has now passed this gate. The checklist does not mean the reasoning
model is complete.

## Recorded Round

Round 1: Contracted World State

Status: accepted on 2026-08-08. See `data/round-01-contracts.json` and
`docs/rounds/01_contracts.md`.

Reference docs:

- `05_core_contracts.md`,
- `07_first_implementation_plan.md`,
- `16_minimum_viable_model_slice.md`,
- `19_architecture_blueprint.md`.

## Pre-Code Gates

Implementation may begin when all of these are true:

- the model identity is documented as a worldmodel, not a gauntlet harness,
- the first slice is limited to contracts and contract validation,
- required contracts are named,
- required status values are named,
- required harness cases are named,
- explicit non-goals are documented,
- evidence format is documented,
- risk review exists,
- docs agree that no frontier claim is allowed from Round 1.

Current status: ready for Round 1 if the user explicitly asks to restart
implementation.

## Round 1 Build Scope

Allowed:

- create `worldmodel/src/contracts.py`,
- create `worldmodel/src/__init__.py`,
- create `worldmodel/experiments/01_contracts_harness.py`,
- create `worldmodel/data/round-01-contracts.json`,
- create `worldmodel/docs/rounds/01_contracts.md`,
- implement contract classes or equivalent structures,
- implement validation,
- implement serialization,
- create physical and virtual example records,
- create invalid-input checks,
- create action-conditioned transition records.

Not allowed:

- learned models,
- physics simulation,
- planners,
- robot controllers,
- simulator-specific logic,
- AI integration adapters,
- optimization claims,
- frontier benchmark claims,
- broad agent architecture beyond the first slice.

## Round 1 Acceptance Checklist

Round 1 can be accepted only if:

- every required contract exists,
- every required contract has required fields,
- serialization round trip succeeds,
- invalid observations are rejected or marked uncertain,
- physical example and virtual example use the same contract family,
- action parameters are preserved in transition records,
- task and outcome status support complete, incomplete, blocked, unsafe, failed,
  and uncertain,
- harness output is saved as evidence,
- round note states what was proven and what was not,
- `13_traceability_map.md` can honestly move relevant items to
  `contract-ready`,
- `17_evidence_ledger.md` has a Round 1 entry or round note equivalent.

## Stop Conditions During Round 1

Stop and report the gap if:

- contract names drift away from `05_core_contracts.md`,
- implementation starts adding planner or physics behavior,
- invalid input is silently trusted,
- physical and virtual examples require incompatible models,
- evidence cannot be reproduced,
- a claim is stronger than the harness proves.

## First Command Sequence

When implementation restarts, the expected sequence is:

1. create the allowed files,
2. implement contracts,
3. implement the harness,
4. run the harness,
5. save evidence,
6. write the round note,
7. update traceability status only if evidence supports it.

This sequence is intentionally boring. Boring foundations make ambitious models
less brittle.
