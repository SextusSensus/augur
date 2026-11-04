# Round 18 External Dataset Conversion And Onboarding Plan

Date frozen: 2026-08-09

Status: **executed and accepted narrowly with 4/4 checks; independent data and
user evidence remain open; see `18_external_dataset_onboarding.md`**

## Question

Can a user map a previously unsupported tabular trajectory layout into the
canonical world-action dataset, validate physical and scientific meaning, run
the existing training recipe, and export evidence without editing converter,
model, mathematics, training-loop, or evaluation source code?

## Honest Evidence Boundary

The first fixture will be generated from the frozen Round 11 trajectories and
then serialized as an unfamiliar CSV layout. It tests format conversion, units,
mapping, provenance, validation, and training integration while retaining a
known semantic oracle. It is not an independently collected dataset and cannot
satisfy the external-data or independent-user claim by itself.

## Supported Source Slice

The initial converter supports one strict row-per-transition CSV family with:

- arbitrary source column names resolved by a declarative mapping;
- complete episode and split identifiers;
- reach and planar-push task labels;
- robot, optional object, goal, and next-state planar positions;
- Cartesian velocity and duration;
- embodiment identifier, actuator gain, payload ratio, and contact efficiency;
- terminal status and outcome;
- centimetre, metre, millisecond, second, centimetre-per-second, and
  metre-per-second unit declarations.

The fixture uses centimetres, centimetres per second, milliseconds, and source
names that do not match canonical fields. Output uses metres, metres per second,
seconds, canonical contracts, and complete dataset manifests.

## User-Supplied Files

```text
external_dataset/
  trajectories.csv
  mapping.json
  provenance.json
```

`mapping.json` declares the protocol version, canonical-to-source field map,
units, frame, task-value map, status-value map, and embodiment semantics.
`provenance.json` declares dataset identity/version, producer, license, source
checksum, and mapping checksum. No executable converter plugin is accepted in
this first path.

## Conversion Pipeline

```text
verify source + mapping hashes
  -> validate mapping schema and units
  -> parse finite typed rows
  -> group and order complete episodes
  -> verify timestamps, step indices, and state continuity
  -> convert units and task/status values
  -> construct canonical typed contracts
  -> verify whole-episode split isolation
  -> write records, manifest, conversion report, and checksums
  -> load through ReplayDataset
  -> run the existing configuration-driven trainer
```

Every inferred or transformed field must appear in the conversion report. The
converter must never guess unknown units, frames, task semantics, missing
states, licenses, or split membership.

## Frozen Comparisons And Gates

Because the format fixture derives from frozen canonical records, semantic
equivalence can be checked directly:

- every episode and transition converts;
- positions and velocities agree within \(10^{-12}\) SI units;
- task, embodiment, action, goal, outcome, terminal, and split meaning agree;
- repeated conversion is byte/digest deterministic;
- complete episodes remain in exactly one split;
- the converted dataset loads through existing canonical validation;
- converted-data training passes the existing acceptance gates;
- model and baseline metrics agree with direct canonical training within
  \(10^{-12}\), excluding dataset/run identity and provenance text.

## Required Negative Cases

The converter must fail closed on unknown units, missing required columns,
non-finite values, duplicate steps, broken state continuity, cross-split episode
leakage, missing license, source checksum mismatch, mapping checksum mismatch,
and unknown mapping fields. Errors must name the affected semantic field and
must occur before training starts.

## Planned Artifacts

- `schemas/tabular_trajectory_mapping.schema.json`: public mapping contract;
- `src/converters.py`: strict declarative tabular converter;
- `convert_dataset.py`: configuration-only command-line entry point;
- `experiments/18_external_dataset_onboarding_harness.py`: conversion,
  equivalence, training, determinism, relocation, and refusal Gauntlet;
- `data/round-18-external-dataset-onboarding.json`: machine evidence;
- `docs/rounds/18_external_dataset_onboarding.md`: result and critic report.

## Claim Boundary

Passing would support no-code conversion for the declared tabular schema and
prove compatibility with one existing training recipe. It would not prove
arbitrary dataset support, real sensor semantics, automatic field discovery,
independent-user usability, safe hardware deployment, or external scientific
validity. Those claims require an independently sourced dataset and a user who
did not implement the platform.
