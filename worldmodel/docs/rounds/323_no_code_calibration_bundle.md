# Round 323: no-code calibration bundle compiler

## Result

Accepted: **PASS, 10/10 preregistered gates**.

The sealed artifact is `data/round-323-no-code-calibration-bundle.json`.

## Delivered workflow

A user supplies JSON-compatible orientation calibration/evaluation pairs,
timestamped jerk calibration/evaluation episodes, and one strict policy manifest.
The compiler validates units, world frame, roles, group identities, reference
provenance, statistical policies, extraction policies, monitoring, label
completion, and claim boundaries before writing.

It emits one canonical bundle containing orientation calibration and coverage,
298 sensor-derived jerk reports, integer jerk calibration and coverage, safety
parameters, an initialized drift monitor, an initialized delayed-label ledger,
section hashes, input/policy hashes, and non-granting status.

## Evidence

- Bundle size: `229,971 bytes`.
- Bundle ID: `9e196f4c...19047a6d`.
- Two supported deployment groups; unknown groups abstain.
- Replay, reversed input records, in-memory output, and written bytes are exact.
- Invalid frame, units, roles, or provenance fail before an output file exists.
- Section and bundle tampering reject.
- The arm jerk bound `11,145,000 rad/s^3` reaches Round 316 without transformation;
  the fixture conservatively abstains.
- Work/memory, hashes, claims, and non-granting authority pass.

## Claim boundary

This establishes a no-code synthetic calibration-artifact path. It does not prove
input truth, physical calibration quality, hardware safety, deployment approval,
or authority.

