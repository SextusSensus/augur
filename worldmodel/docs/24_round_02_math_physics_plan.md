# Round 02 Math And Physics Plan

This document previews the second implementation round. It should only be used
after Round 01 has passed and the traceability map can honestly mark foundation
items as `contract-ready`.

Round 02 is where the model begins moving from representation toward grounded
reasoning. It is still not a full planner, learned model, robot controller, or
frontier-comparable system.

## Round Target

Round 02: Grounded Quantities And Constraints

Goal:

Add minimal mathematical and physical structure so the model can represent
quantities, evaluate constraints, produce simple action-conditioned transition
estimates, and record measurable prediction or constraint results.

## Prerequisites

Round 02 may begin only after:

- Round 01 contracts exist,
- Round 01 harness passes,
- evidence exists for contract serialization and validation,
- physical and virtual examples use the same contract family,
- invalid observations are rejected or marked uncertain,
- `13_traceability_map.md` has been updated honestly,
- no Round 01 artifact claims planning, optimization, or frontier reasoning.

## Required Additions

Round 02 should add the smallest useful support for:

- typed or documented quantities,
- units or measurement meanings,
- simple spatial relationships,
- simple temporal relationships,
- constraints that can be evaluated,
- action parameters that influence transition estimates,
- uncertainty changes when inputs are missing or noisy,
- prediction traces that can later be compared to outcomes.

## Example Capability

A minimal physical case may include:

- an object with position, size, approximate mass, and stability flag,
- an actor with limited capability,
- a target location,
- an unsafe zone or obstacle,
- two possible movement actions with different parameters,
- a constraint evaluator that can flag unsafe or invalid actions,
- transition records that differ when action parameters differ.

The point is not to simulate full physics. The point is to make physical
structure affect model behavior.

## Required Harness Cases

The Round 02 harness should include:

1. Quantity validation

Physical quantities have units or documented meanings. Missing or malformed
quantities are rejected or marked uncertain.

2. Constraint effect

Changing a constraint changes whether an action is valid, unsafe, blocked, or
allowed.

3. Action-conditioned transition

Changing action parameters changes the transition estimate.

4. Uncertainty effect

Missing or noisy state increases uncertainty and changes at least one decision,
status, or prediction confidence.

5. Baseline comparison seed

The harness records at least one naive baseline, even if Round 02 only prepares
for later optimization.

## Pass Bar

Round 02 passes only if:

- quantities are explicit,
- constraints affect status or transition estimates,
- action parameters affect predicted change,
- uncertainty affects at least one output,
- evidence is saved,
- the round note states limitations,
- no full optimization or frontier claim is made.

## Explicit Non-Goals

Do not implement:

- neural training,
- general physics simulation,
- multi-step planning,
- learned world modeling,
- robot control,
- broad environment adapters,
- collaboration reasoning,
- frontier benchmark claims.

## Honest Claim After Round 02

If Round 02 passes, the honest claim is:

The worldmodel has early mathematical and physical grounding for quantities,
constraints, uncertainty, and simple action-conditioned transitions.

The honest claim is not:

The worldmodel can solve physical-world problems generally, optimize plans, or
compete with frontier embodied-reasoning models.

## Traceability Impact

Round 02 may advance:

- Math and physics grounding,
- Physical-world task reasoning,
- Optimization preparation,
- Uncertainty,
- Safety.

Expected status after a narrow successful Round 02:

- some items may move from `not-started` to `implemented` or `demonstrated`,
- optimization should remain below `baseline-beating` unless a real measured
  comparison exists,
- frontier comparability remains unavailable.

## Stop Conditions

Stop and report the gap if:

- physics terms do not affect outputs,
- quantities lack units or documented meaning,
- uncertainty is only text,
- constraints are recorded but ignored,
- a planner starts emerging before the grounding layer is proven,
- the round claims more than the harness proves.
