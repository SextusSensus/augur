# Round 01 Gauntlet Prompt

This document provides the prompt structure to use when implementation restarts.
It applies the gauntlet style to the first implementation slice without making
the gauntlet itself the product.

## Round Target

Round 01: Contracted World State

Goal:

Implement and verify the core contracts needed for the worldmodel to represent
physical and virtual task state, actions, transitions, constraints,
uncertainty, and outcomes.

This round must not claim to implement frontier reasoning, planning,
optimization, physics dynamics, learned models, robot control, or AI-system
integration.

## Required Context

Before running this prompt, read:

- `05_core_contracts.md`,
- `06_gauntlet_protocol.md`,
- `07_first_implementation_plan.md`,
- `13_traceability_map.md`,
- `16_minimum_viable_model_slice.md`,
- `17_evidence_ledger.md`,
- `18_design_risk_register.md`,
- `20_ready_to_code_checklist.md`.

## Prompt

```text
You are implementing Round 01: Contracted World State for the worldmodel.

The product is the worldmodel. The gauntlet is only the prompting and harness
method.

Builder role:
- Implement only the allowed Round 1 files and behavior.
- Create core contracts for Observation, State, Entity, Relation, Action,
  Transition, Constraint, Task, Prediction, Uncertainty, Outcome, and Adapter.
- Include validation, serialization, invalid-observation handling, physical and
  virtual examples, task/outcome status values, and action-conditioned
  transition records.
- Do not add planners, physics engines, learned models, robot adapters,
  simulator adapters, AI integration adapters, optimization claims, or frontier
  benchmark claims.

Critic role:
- Attack the implementation before accepting it.
- Check whether the contracts are too loose.
- Check whether invalid input is silently trusted.
- Check whether physical and virtual examples use the same contract family.
- Check whether action parameters are actually preserved.
- Check whether any model logic is hiding inside contracts.
- Check whether the round claims more than contract readiness.

Verifier role:
- Run the contract harness.
- Confirm required files exist.
- Confirm every required contract exists.
- Confirm serialization round trips preserve required fields.
- Confirm invalid observations are rejected or marked uncertain.
- Confirm physical and virtual examples both pass through the same contracts.
- Confirm task and outcome status support complete, incomplete, blocked,
  unsafe, failed, and uncertain.
- Confirm evidence is saved.

Integrator role:
- Update the round note with what passed, what failed, and what remains
  unproven.
- Update the evidence ledger or round note equivalent.
- Update traceability only where evidence supports `contract-ready`.
- Keep the docs aligned with implementation.

Acceptance rule:
Accept Round 01 only if the harness passes and the evidence proves contract
readiness without claiming planning, optimization, physics dynamics, or frontier
comparability.

If anything fails, stop and report the gap instead of continuing into broader
implementation.
```

## Expected Output

When the round is run, the implementation should produce:

- `worldmodel/src/contracts.py`,
- `worldmodel/src/__init__.py`,
- `worldmodel/experiments/01_contracts_harness.py`,
- `worldmodel/data/round-01-contracts.json`,
- `worldmodel/docs/rounds/01_contracts.md`.

## Acceptance Summary Template

```text
Round:
Status:
Harness command:
Evidence artifact:
Claim strength:
Requirements advanced:
Traceability updates:
What this proves:
What this does not prove:
Next round candidate:
```

## Non-Negotiable Boundary

Round 01 can only prove `contract-ready` status. It cannot prove that the model
can reason physically, optimize actions, collaborate intelligently, or compete
with frontier models.

Those later claims require later gauntlet rounds with measurable evidence.
