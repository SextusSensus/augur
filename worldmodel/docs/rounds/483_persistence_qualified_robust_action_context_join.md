# Round 483: persistence-qualified robust-action context join

## Result

PASS. ABI v147 performs the first explicit join between a robust typed robot-action
proposal and persistent physical evidence. Admission requires exact embodiment and
action-space equality plus collection-wide qualification at one declared threshold.

The focused admitted proposal uses persistence threshold 2 and preserves:

| Field | Value |
|---|---:|
| candidate ID | 20001 |
| control mode | joint position |
| channel count | 2 |
| proposed values | `[0.1, -0.2]` |

Separate valid fixtures produce accepted abstentions for insufficient persistence,
context mismatch, and action unavailability. These are semantic abstentions rather
than malformed-input failures.

## Verification

- Native C/C++ suite: 150/150 passed.
- Focused ABI v147 verifier: all eight gates passed.
- ABI v146 context and ABI v105 action certificates and summaries are independently
  validated and content-bound.
- Threshold labels, collection decisions, and every regime decision are checked for
  consistency before admission.
- Candidate, action context, live state, schema, channel axes, units, values, and
  bounds are preserved exactly for admitted proposals.
- Altered matrices, summaries, action fields, nonfinite values, hidden channels,
  invalid thresholds, reserved fields, and aliases reject atomically.
- Repeated evaluation is byte-deterministic.
- Installed package version 1.47.0 exposes ABI v147.
- An independent installed-package C consumer configured, compiled, linked, and ran.
- Installed and source ABI v147 headers are byte-identical (SHA-256
  `35B4BFC157A968635ED3D9E400855285E7AF5DA492558A6498016DA8FDCCFF23`).

Machine-readable evidence is in
`data/round-483-persistence-qualified-robust-action-context-join.json`.

## Claim boundary

Admission proves identity-level embodiment/action-space agreement and finite observed
persistence at the declared threshold. Clock compatibility, present-time freshness,
minimax optimality, safety, controller authority, hardware approval, and execution
authority remain unproven and denied.

