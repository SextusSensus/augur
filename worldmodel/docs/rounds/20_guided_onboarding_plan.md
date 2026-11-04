# Round 20 Guided No-Code Onboarding Plan

Date preregistered: 2026-08-09  
Status: **preregistered before implementation**

## Product Question

Can a person who has the repository and Python create, validate, train, inspect,
and export a supported external-data world-model project using guided commands
without editing source code, configuration files, model mathematics, losses,
or evaluation logic?

## Relationship To The Independent-User Claim

Round 20 has two distinct gates:

1. **mechanism gate:** an automated hermetic harness proves that the documented
   workflow functions from a fresh directory and refuses invalid use;
2. **human gate:** a person who did not implement the workflow follows only the
   user guide, records their actions and confusion, and reaches the same
   inspectable result without developer intervention.

The automated gate cannot substitute for the human gate. Until a qualifying
person completes the pilot, the result must be called **pilot-ready**, not
independently usable or complete no-code training.

## Supported Template

The first catalog entry is the pinned Round 19
`lerobot/pusht_keypoints` structured simulated dataset. It retains the exact
revision, SHA-256, Apache-2.0 license, native-coordinate semantic boundary,
episode split, matched baselines, and one-step vector-dynamics recipe accepted
in Round 19. No visual data are read.

The CLI must expose the template's limitations before project creation:

- simulated data;
- one task and one embodiment;
- source-native coordinates, not declared SI units;
- one-step environment-keypoint prediction;
- no collision, force, real-robot, or hardware approval.

## Frozen User Journey

From the repository root, the supported journey is:

```text
catalog
  -> create project from a named template
  -> validate project and pinned data
  -> train and evaluate
  -> inspect status, metrics, and limitations
  -> export a self-contained reasoning-model package
```

Every command must support machine-readable JSON output. The create command
must generate all configuration needed for later commands. The user may choose
only a project name, owner, destination, and supported template; no scientific
hyperparameter is required.

## Required Package

A successful project exports:

- resolved project and source provenance;
- selected action-conditioned weights;
- action-ablated and persistence comparison metrics;
- dataset validation and split report;
- training/evaluation status with explicit gates;
- model card and usage instructions;
- artifact manifest containing SHA-256 for every package file.

Status vocabulary is frozen:

- `created`: project definition exists;
- `validated`: external data and semantics passed supported checks;
- `trained`: deterministic fitting completed;
- `evaluated`: held-out metrics and comparisons completed;
- `simulation_eligible`: all Round 19 scientific gates pass;
- `hardware_approved`: always false for this template.

## Automated Acceptance Gates

The mechanism passes only if all gates pass in a temporary directory outside
the source tree:

1. catalog output names the template and limitations;
2. create requires no handwritten configuration and is deterministic;
3. validation verifies the pinned source and reports all dataset/split facts;
4. training produces every required package artifact;
5. inspection reports metrics, status, source lineage, and limitations;
6. exported weights and metrics match direct Round 19 execution;
7. relocating an equivalent project preserves scientific identity and model
   bytes;
8. a second training request refuses to overwrite the package;
9. unknown template, path traversal, corrupted project, changed source hash,
   and unsupported override are refused clearly;
10. the workflow imports no visual model and reads no image/video fields.

## Human Pilot Evidence Form

The non-implementer records:

- anonymized participant identifier and relevant experience;
- exact repository revision, operating system, Python version, and commands;
- start/end time and active minutes;
- every error, question, documentation lookup, and intervention;
- whether any source/config file was edited;
- final package digest and reported model status;
- comprehension answers distinguishing trained, simulation eligible, and
  hardware approved;
- a short qualitative usability report.

Human acceptance requires successful completion without source/config edits or
developer intervention, matching scientific artifact identity, and correct
answers to all status/safety questions. Confusion and failed attempts remain
part of the evidence and must not be deleted.

## Claim Boundary

Automated passing supports only a pilot-ready guided mechanism for one template.
Human passing supports one independently executed workflow, not universal
usability. Neither gate supports arbitrary datasets, automatic semantics,
general robotics training, physical validity, or hardware deployment.

## Planned Artifacts

- `src/onboarding.py`: catalog, project lifecycle, package creation, and audit;
- `onboard.py`: public command-line entry point;
- `schemas/onboarding_project.schema.json`: generated project contract;
- `experiments/20_guided_onboarding_harness.py`: hermetic mechanism Gauntlet;
- `docs/rounds/20_guided_onboarding.md`: results and critic;
- `docs/rounds/20_fresh_user_pilot.md`: participant instructions and evidence
  form;
- `data/round-20-guided-onboarding.json`: automated evidence.
