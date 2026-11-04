# Round 472: evidence-bound physical-regime descriptor

## Result

PASS. ABI v136 replaces a free-standing physical-regime declaration with a
descriptor content-bound to four supplied evidence receipts: discrete contact mode,
dimensionless friction, payload mass in kilograms, and disturbance-force magnitude in
newtons. All four receipts refer to one final observation, embodiment, clock domain,
observation tick, and final-evaluation partition.

The focused fixture intentionally exercises different source declarations:

| Quantity | Declared source | Calibration treatment |
|---|---|---|
| Contact mode | direct | uncalibrated |
| Friction interval | calibrated estimator | calibration and uncertainty provenance required |
| Payload interval | operator | uncalibrated |
| Disturbance interval | simulator | uncalibrated |

These source labels are provenance, not endorsements. In particular, a simulator
receipt is not promoted to real-world ground truth and a calibrated-estimator receipt
does not prove estimator correctness.

## Binding contract

- Receipt order and quantity kinds are exact: contact, friction, payload, disturbance.
- Every receipt binds the same final-audit identity, observation identity,
  embodiment, clock domain, observation tick, and final partition.
- Contact is discrete; friction is dimensionless; payload is in kilograms; and
  disturbance magnitude is in newtons.
- Continuous intervals are finite, nonnegative, ordered, and contained by the
  corresponding descriptor interval.
- A calibrated receipt carries nonzero calibration and uncertainty-provenance
  identities; an uncalibrated receipt carries neither.
- A calibrated-estimator source may not masquerade as uncalibrated.
- The evidence-bound regime key is derived from validated receipt quantities, while
  receipt identities and source/calibration metadata remain separately traceable.
- The result remains proposal-only and grants no execution or hardware authority.

## Verification

- Native C/C++ suite: 139/139 passed.
- Focused ABI v136 verifier: all nine gates passed.
- Twenty-nine crossed-observation, stale-time, unit, source, calibration,
  noncontainment, nonfinite, truth-claim, reserved-field, duplicate, and alias attacks
  reject atomically.
- Deterministic repeated binding produced the same result.
- Installed package version 1.36.0 exposes ABI v136.
- An independent installed-package C consumer configured, compiled, linked, and ran.
- Installed and source ABI v136 headers are byte-identical (SHA-256
  `401B971CCF8F4680DBB89AF5AC9A93EE06D55447A36064A89D2F63B915C523FA`).

Machine-readable evidence is in
`data/round-472-evidence-bound-physical-regime-descriptor.json`.

## Claim boundary

This round proves that a regime key is traceably supported by structurally compatible
supplied evidence. It does not prove sensor truth, estimator correctness,
environmental completeness, causal validity, representative sampling, future
coverage, model adequacy, safety, hardware readiness, or execution authority.
