# Round 18 Declarative External-Style Dataset Onboarding

Date: 2026-08-09

## Decision

Round result: **4/4 PASS**  
Accepted boundary: **strict no-code conversion and training integration for one
versioned tabular trajectory schema**  
Independent external dataset: **not tested**  
Independent user pilot: **not tested**  
Project completion: **false**

## Question

Can a user provide an unfamiliar CSV layout, declarative field/unit/value
mapping, and provenance record, then produce a canonical training dataset and
accepted package without modifying converter, model, mathematics, training, or
evaluation code?

## Fixture And Honesty Boundary

The test fixture mechanically reserializes the frozen Round 11 canonical
dataset into 26 vendor-style columns whose names do not match canonical fields.
Lengths use centimetres, velocities centimetres per second, and time
milliseconds. Task and outcome values use source-specific codes. The converter
does not know these names or codes until it reads `mapping.json`.

Because the underlying trajectories originate inside this repository, they
provide an exact semantic oracle but no independent scientific diversity. This
round tests the onboarding mechanism, not the validity or usefulness of an
external robotics dataset.

## Public Input Contract

The supported source directory contains:

```text
external_dataset/
  trajectories.csv
  mapping.json
  provenance.json
```

The versioned mapping declares exact canonical-to-source columns, frame, units,
task codes, and status codes. Provenance declares dataset identity/version,
producer, license, and SHA-256 hashes for source and mapping. The converter
accepts no executable plugin and guesses no missing semantics.

## Conversion

The converter verifies both hashes, validates the mapping, parses finite typed
values, converts units, groups complete episodes, checks step order and state
continuity, enforces split isolation, constructs canonical contracts, and emits
records, manifest, and conversion report.

Decimal arithmetic is used before the final canonical float conversion. This
was required by the frozen \(10^{-12}\) training-equivalence gate: ordinary
binary multiplication introduced only \(6.2\times10^{-17}\) m position drift,
but fitting amplified it to roughly \(1.5\times10^{-11}\) in one metric. The
gate was preserved; exact decimal source-unit serialization and conversion
reduced both semantic and training differences to zero.

## Results

| Measure | Result |
| --- | ---: |
| episodes converted | 108/108 |
| transitions converted | 1,289/1,289 |
| train / validation / test episodes | 78 / 18 / 12 |
| maximum position difference | 0.0 m |
| maximum velocity difference | 0.0 m/s |
| task/embodiment/goal/outcome/split match | 100% |
| repeated records byte-identical | yes |
| relocated-input output identical | yes |
| CLI conversion identical | yes |

The converted dataset passes the existing canonical loader and Stage-A trainer.
Training completes, evaluation completes, all existing acceptance gates pass,
the package is simulation eligible, and it remains hardware ineligible.

Compared with direct canonical training, absolute differences are exactly zero
for conditioned ratio, model RMSE, unconditioned-baseline RMSE, source interval
radius, target coverage, and maximum observed action speed.

## Negative Cases

All ten pre-registered cases fail before training:

1. unknown length unit;
2. missing required source column;
3. non-finite numeric value;
4. duplicate transition step;
5. broken state continuity;
6. one episode appearing in multiple splits;
7. missing license;
8. source checksum mismatch;
9. mapping checksum mismatch;
10. unknown mapping field.

## Accepted Claim And Limits

Accepted: a standard user can convert the declared CSV trajectory family and
run an existing training recipe using data, mapping, provenance, and CLI/config
only. Unit transformation, contract construction, validation, evidence, and
package generation are platform-owned.

Not accepted: arbitrary formats, automatic semantic discovery, independently
collected data, raw sensor conversion, image/video ingestion, different robot
kinematics, arbitrary actions/tasks, independent-user usability, physical
validity, or hardware approval.

The critical external-data/no-code gap remains partially open. Converter code
now exists, but completion still requires at least one independently sourced
compatible dataset and a person who did not implement the platform to complete
mapping, error correction, training, export, and runtime integration.

## Artifacts

- `schemas/tabular_trajectory_mapping.schema.json`: mapping schema.
- `src/converters.py`: strict converter and report generation.
- `convert_dataset.py`: configuration-only CLI.
- `configs/round18_external_onboarding.json`: frozen gates.
- `experiments/18_external_dataset_onboarding_harness.py`: four-case Gauntlet.
- `data/round-18-external-dataset-onboarding.json`: machine evidence.

## Next Direction

The next software task should support an actual public compatible dataset or a
small independently authored fixture with documented provenance, then conduct a
fresh-user onboarding pilot. If no compatible dataset exists, create a public
adapter specification and ask an external contributor to produce the fixture;
do not relabel repository-derived data as external evidence.
