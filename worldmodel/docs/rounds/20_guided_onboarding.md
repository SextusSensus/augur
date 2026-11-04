# Round 20 Guided No-Code Onboarding Mechanism

Date: 2026-08-09

## Decision

Automated mechanism result: **10/10 PASS — pilot-ready**  
Independent human result: **not run**  
Complete no-code claim: **not accepted**  
Project completion: **false**

## What Was Built

Round 20 turns the Round 19 scientific path into a public lifecycle with five
commands:

```text
catalog -> create -> validate -> train -> inspect
```

`catalog` discloses the template, modality, license, recipe, and limitations.
`create` asks only for a supported template, project identifier, owner, and
destination, then generates the complete project contract. `validate` obtains
and checksum-verifies the pinned structured dataset and reports its episode,
split, continuity, and semantic facts. `train` fits and evaluates the matched
models and exports a verified package. `inspect` verifies every packaged file
before reporting lineage, metrics, gates, statuses, and limitations.

No command requires a handwritten loader, JSON configuration, equation, loss,
hyperparameter, model, or evaluation harness.

## Automated Evidence

The harness executes two equivalent projects in separate fresh temporary
directories through the public CLI process. Both projects download and verify
the pinned LeRobot source, validate 206 episodes and 25,650 frames, train on
episode-isolated splits, and export identical package trees.

| Gate | Result |
| --- | --- |
| catalog discloses template and limits | pass |
| generated project is deterministic | pass |
| pinned data validation | pass |
| complete export package | pass |
| inspectable status and metrics | pass |
| exact Round 19 scientific equivalence | pass |
| relocation preserves scientific artifacts | pass |
| overwrite refusal | pass |
| invalid-use refusals | pass |
| reasoning-only pathway | pass |

The selected model bytes and all frozen scientific metrics exactly match Round
19. The location-independent run identifier is `e63f4c8583d5e60d`. Two full
harness executions produced the same evidence SHA-256:
`999a03e1d5c3d6b35ae9b1d078b4234c53d910b16845519b6ac1d6a555b00bd4`.

The exported package contains resolved configuration, weights, dataset
validation, evaluation and gates, lifecycle status, model card, integration
guide, and a manifest that hashes every other artifact. Inspection reports:

```text
created: true
validated: true
trained: true
evaluated: true
simulation_eligible: true
hardware_approved: false
```

## Refusal Evidence

Six invalid operations are rejected with machine-readable errors:

1. training over an existing package;
2. unknown template;
3. malformed project JSON;
4. changed pinned source hash;
5. unsupported scientific override; and
6. project path traversal.

## Critic And Claim Boundary

The automated harness proves software mechanics, reproducibility, and the
absence of required code/config editing. It does not prove that documentation
is understandable to a new person, that errors are actionable in practice, or
that no unstated expertise is required. The project team designed and executed
the automation, so calling this an independent-user pass would be circular.

Accordingly, Round 20 is **pilot-ready**. The independent human gate remains
open until a qualifying non-implementer follows
`docs/rounds/20_fresh_user_pilot.md`, retains all failures and questions, edits
no source or configuration, receives no developer intervention, reproduces the
scientific artifact, and correctly explains why the package is not hardware
approved.

The one template is simulated, single-task, single-embodiment, native-unit, and
one-step. This is not arbitrary-data onboarding, automatic semantic discovery,
real-robot training, long-horizon reasoning, or hardware safety evidence.

## Artifacts

- `schemas/onboarding_project.schema.json`: generated-project contract.
- `src/onboarding.py`: catalog, validation, training, packaging, and audit.
- `onboard.py`: public guided CLI.
- `experiments/20_guided_onboarding_harness.py`: hermetic lifecycle Gauntlet.
- `data/round-20-guided-onboarding.json`: deterministic machine evidence.
- `docs/rounds/20_guided_onboarding_plan.md`: preregistered gates.
- `docs/rounds/20_fresh_user_pilot.md`: independent participant instructions.

## Next Direction

Have a qualifying new participant execute the pilot unchanged. In parallel,
begin the separate physically calibrated real/HIL data and safety program; a
successful usability pilot must never be interpreted as hardware approval.
