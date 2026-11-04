# Assumptions And Open Questions

This document separates current assumptions from open questions. It helps future
implementation avoid treating undecided design choices as settled truth.

Audit date: 2026-08-02

## Current Assumptions

### A1: The product is a general worldmodel

Assumption:

The model should be reusable across physical tasks, virtual tasks,
collaboration, and possible AI-system integration.

Status: accepted unless superseded by user direction.

Impact:

Core contracts must stay environment-neutral.

### A2: Gauntlet is the method, not the product

Assumption:

Gauntlet prompting and harnessing are used to pressure-test the build. They do
not define the thing being built.

Status: accepted.

Impact:

Evidence must prove model capability, not just loop completion.

### A3: Round 1 starts with contracts only

Assumption:

The first implementation round should create contracts and a contract harness,
not planners, physics simulation, adapters, or learned models.

Status: accepted.

Impact:

The first code slice is intentionally narrow.

### A4: Mathematics and physics are grounding layers

Assumption:

Core mathematics and physics should influence state, prediction, constraints,
optimization, and performance measurement where relevant.

Status: accepted.

Impact:

Physical-sounding labels without behavioral effect should be rejected.

### A5: Physical and virtual tasks share one model identity

Assumption:

Physical and virtual tasks may need different adapters, but they should map into
the same core model concepts.

Status: accepted.

Impact:

Adapters translate; they do not become hidden models.

### A6: Frontier comparability requires broad evidence

Assumption:

No single demo, benchmark, or harness round can prove frontier comparability.

Status: accepted.

Impact:

Completion requires a requirement-by-requirement audit.

## Open Questions

### Q1: How deep should physical dynamics go?

Question:

Should early physics grounding stay at simple deterministic constraints and
transition estimates, or should later rounds include richer dynamics such as
contact, momentum, friction, stability, or energy models?

Can decide later: yes.

Why later:

Round 1 does not need this. Round 2 can begin with minimal grounded quantities
and constraints.

### Q2: What environments should the first physical and virtual adapters target?

Question:

Should the first adapters target synthetic examples, a simulator, a game-like
environment, robot logs, or another controlled environment?

Can decide later: yes.

Why later:

Round 4 owns adapter proof. Round 1 should stay adapter-free.

### Q3: What programming language should implementation use?

Question:

Should the first contract implementation be Python, TypeScript, or another
language?

Can decide later: no, unless the user redirects before Round 1 coding.

Current decision:

Use Python for Round 1 contracts. See `09_architecture_decisions.md` ADR-004.

### Q4: What counts as a frontier reference at evaluation time?

Question:

Which frontier systems and benchmarks should be considered current when Round 6
runs?

Can decide later: yes.

Why later:

Reference state changes over time. `11_source_provenance.md` must be refreshed
before frontier claims.

### Q5: Should learned components exist?

Question:

Will the worldmodel eventually include learned predictors, learned policies, or
neural components?

Can decide later: yes.

Boundary:

Learned components must not appear before the contract and grounding layers have
evidence.

### Q6: How should other AI systems call the model?

Question:

Should integration happen through a library API, service interface, tool call,
or adapter contract?

Can decide later: yes.

Boundary:

AI integration is a use case, not the model identity.

## Architecture-Changing Questions

These questions should trigger a design decision before implementation changes:

- Should physical and virtual tasks use separate model cores?
- Should gauntlet prompts become runtime behavior instead of build process?
- Should adapters own planning or prediction logic?
- Should the model optimize without measurable objectives?
- Should frontier comparison be claimed without broad harness evidence?

Current answer to all of these is no.

If any answer changes, update `09_architecture_decisions.md`,
`12_model_requirements.md`, and `13_traceability_map.md`.

## Current Decision Posture

The project has enough settled assumptions to begin Round 1 implementation when
the user explicitly asks for coding.

The open questions do not block Round 1 because Round 1 is limited to contracts
and contract validation.
