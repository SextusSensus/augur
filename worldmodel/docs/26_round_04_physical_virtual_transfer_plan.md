# Round 04 Physical And Virtual Transfer Plan

This document previews the fourth implementation round. It should only be used
after contracts, math/physics grounding, and narrow planning/counterfactual
behavior have evidence.

Round 04 proves that the same worldmodel identity can operate across physical
and virtual task settings. It must not hide separate models behind a shared
name.

## Round Target

Round 04: Shared Model Across Physical And Virtual Tasks

Goal:

Add minimal physical and virtual adapters that map different environment inputs
into the same core observation, state, action, prediction, uncertainty, and
outcome contracts.

## Prerequisites

Round 04 may begin only after:

- Round 01 contract evidence exists,
- Round 02 grounding evidence exists,
- Round 03 planning/counterfactual evidence exists,
- physical and virtual task concepts are already representable through shared
  contracts,
- adapter boundaries are documented,
- no adapter is allowed to own core reasoning.

## Required Additions

Round 04 should add:

- a minimal physical adapter example,
- a minimal virtual adapter example,
- adapter metadata,
- explicit mapping from external observation to worldmodel `Observation`,
- explicit mapping from model action recommendation to external action request,
- tests that both adapters use the same contract family,
- evidence that adapter-specific differences are documented.

## Physical Adapter Shape

The physical adapter may represent:

- sensor or structured physical observation,
- physical actor,
- object,
- position or spatial relation,
- approximate quantity,
- safety constraint,
- physical action request.

The physical adapter must not implement hidden planning or hidden physics
reasoning that bypasses the model.

## Virtual Adapter Shape

The virtual adapter may represent:

- simulated environment state,
- virtual actor,
- virtual object or resource,
- rule or permission constraint,
- task progress,
- virtual action request.

The virtual adapter must not become a separate virtual-only model with different
semantics.

## Required Harness Cases

The Round 04 harness should include:

1. Shared contract mapping

A physical observation and a virtual observation both map into the same
worldmodel contract family.

2. Adapter metadata preservation

Source, environment, time/order, confidence, and adapter-specific metadata are
preserved without becoming core model identity.

3. Same task, different environment

A task with comparable structure is represented in physical and virtual form.

4. Action translation

The model's selected or evaluated action can be translated back into a physical
or virtual action request without changing core semantics.

5. Adapter boundary check

Tests confirm that reasoning-critical behavior remains in the model layer, not
inside adapter-specific shortcuts.

## Pass Bar

Round 04 passes only if:

- physical and virtual examples use the same contracts,
- adapter-specific fields are explicit,
- adapter mappings are tested,
- core model semantics do not fork,
- evidence is saved,
- critic note states what remains unproven.

## Explicit Non-Goals

Do not claim:

- general transfer across all environments,
- real robot deployment readiness,
- simulation-to-real mastery,
- robust virtual-agent competence,
- collaboration intelligence,
- frontier comparability.

Round 04 proves early transfer structure, not final cross-environment mastery.

## Honest Claim After Round 04

If Round 04 passes, the honest claim is:

The worldmodel can accept physical and virtual task inputs through separate
adapters while preserving one shared model identity and contract family.

The honest claim is not:

The model can solve all physical and virtual tasks, or transfer robustly across
arbitrary real and simulated environments.

## Traceability Impact

Round 04 may advance:

- Physical/virtual transfer,
- AI-system integration preparation,
- State understanding,
- Action-conditioned prediction,
- Evidence discipline.

Expected claim strength:

- `demonstrated` for narrow adapter transfer,
- possibly `measured` if mapping consistency is scored,
- not `robust`,
- not `frontier-comparable`.

## Stop Conditions

Stop and report the gap if:

- physical and virtual paths use incompatible contracts,
- adapter metadata is lost,
- adapter code performs hidden planning,
- adapter shortcuts create fake model intelligence,
- the same task cannot be represented across both environments,
- the round claims more than narrow transfer evidence.
