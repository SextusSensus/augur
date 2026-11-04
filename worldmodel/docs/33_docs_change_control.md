# Docs Change Control

This document defines how the docs foundation should change from this point
forward.

Round 01 is implemented and accepted. Future documentation work should clarify,
correct, record evidence, or unblock implementation rather than expand
endlessly.

## Current Docs Status

Status: Rounds 01 through 05 accepted within narrow boundaries; Round 06 audit
accepted with project completion false; Round 07 dataset work is accepted;
Round 08 learned dynamics is accepted; Round 09 multi-step uncertainty work is
accepted; Round 10 learned-model planning is accepted; Round 11
cross-embodiment and external transfer is next.

This means contract implementation and evidence exist. It does not mean a
physical reasoning model, trained model, complete system, or frontier-comparable
result exists.

## When To Add New Docs

Add a new doc only if it does one of these:

- records a new architecture decision,
- resolves an open question,
- defines a missing requirement,
- clarifies a harness/evidence rule,
- records a source refresh,
- documents a completed gauntlet round,
- captures a material design risk,
- records a completion or non-completion audit.

## When To Edit Existing Docs Instead

Edit an existing doc instead of creating a new one when:

- the change updates inventory,
- a milestone status changes,
- a wording fix improves clarity,
- a reference link changes,
- a round status changes,
- an assumption becomes a decision.

## When To Stop Editing Docs

Stop docs-only work and wait for implementation direction when:

- the proposed doc repeats an existing rule,
- the proposed doc adds no new gate, decision, or evidence standard,
- the next useful action is already listed in `29_implementation_backlog.md`,
- the docs foundation already answers the implementation question.

At the current state, the next non-doc action is Round 07 dataset and replay
implementation.

## Required Updates After Implementation Starts

When Round 01 implementation starts, update:

- `08_milestone_checklist.md`,
- `13_traceability_map.md`,
- `17_evidence_ledger.md` or `docs/rounds/01_contracts.md`,
- `23_current_state_audit.md`,
- `29_implementation_backlog.md`,
- `31_docs_manifest.md` if new folders/files exist.

## Change-Control Rule

Every future docs change should answer:

- What does this clarify or decide?
- Which future implementation or evaluation step does it unblock?
- Does this belong in an existing doc instead?
- Does this preserve the distinction between the worldmodel and the gauntlet?
- Does this keep the goal active until evidence proves completion?

If the answer is weak, do not add the doc.
