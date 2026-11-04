# Round 152: Streaming Record-Derived Coverage

Date: 2026-08-10  
Decision: accepted, 7/7 gates  
Training calls: 0

## Outcome

Round 152 replaces self-declared coverage with measurements streamed from the
accepted Round 144 observational population and Round 149 on-policy
interventions, joined through the frozen Round 145 role manifest. The generated
onboarding-compatible dataset manifest has SHA-256
`313b906f2ed8833da20a7844ea390423301f3555ef6eadc8956f4a7f619e4327` and
reproduces byte-for-byte in an independent process.

The derivation reads 17,280 observational programs and 87,480 on-policy
interventions, accounting for:

- 97,200 observational fit transitions,
- 87,480 on-policy fit transitions,
- 75,600 calibration transitions,
- 65,556 contact and 194,724 noncontact records,
- seven distinct actions,
- six mechanism settings,
- recursive branch depths 1 through 9.

Across 236,532,477 bytes of population artifacts, the incremental parser uses a
maximum 72,284-byte buffer, or approximately `0.0306%` of the population size.

## Negative compatibility finding

The record-derived combined envelope is materially broader than the Round 151
declared fixture:

| Quantity | Round 151 declaration | Record-derived |
| --- | ---: | ---: |
| Distinct actions | 5 | 7 |
| Maximum absolute position | 1.455 m | 1.676954 m |
| Maximum object speed | 0.884442 m/s | 5.204218 m/s |

The reference embodiment declares a `1.5 m/s` maximum object-speed envelope.
The compatibility validator therefore correctly refuses the generated combined
manifest before training.

## Interpretation

Round 151 remains evidence that the semantic compatibility mechanism and its
refusals operate as designed. It is not evidence that the full combined corpus
fits the reference embodiment. Round 152 supersedes the fixture's declared
coverage values with record-derived values and records the incompatibility.

This is a useful infrastructure result: a self-service platform must derive
physical ranges from data, not trust manually entered summaries. It must refuse
or require an explicit, scientifically justified data policy when observed
states exceed an embodiment's declared deployment envelope.

## Next step

Separate observed-state coverage from commanded-action limits and define an
explicit training-data policy for out-of-envelope simulator states. Candidate
policies—retain for world-dynamics learning, stratify, clip only after proving
semantic validity, or exclude with a recorded reason—must be preregistered and
audited. Silent clipping is forbidden. No training is authorized by this result.

