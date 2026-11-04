# Round 466: held-out dynamics-prediction audit

## Result

PASS. ABI v130 evaluates one ABI v129 interval prediction against a separately
content-bound future physical-state snapshot at the exact prediction horizon. It
reports finite nominal errors and distinguishes interval containment, partial overlap,
and disjointness without feeding the evaluation observation back into the predictor.

The focused fixture contains 17 continuous channels and one discrete contact channel.
It deliberately produces 10 contained, four partially overlapping, and three disjoint
continuous intervals, plus one discrete match. The exact empirical containment fraction
is therefore

\[
\widehat C=\frac{N_{\mathrm{contained}}}{N_{\mathrm{continuous}}}
=\frac{10}{17}.
\]

For each continuous channel the audit also records

\[
e_i=x_i^{\mathrm{observed}}-\widehat x_i,
\qquad |e_i|,
\]

while contact activity is compared as a discrete match or mismatch and receives no
fabricated continuous error.

## Evidence discipline

- Prediction, training transition, future observation, and evaluation timing are each
  independently content-bound.
- The observation must share the prediction's channel schema, embodiment, action space,
  and clock domain.
- The timing receipt binds the transition's after-tick as its anchor, the observation
  tick, the clock scale, and the reduced exact elapsed duration.
- Training and evaluation partition identifiers must differ and disjointness must be
  declared explicitly.
- Crossed identities, reused partitions, forged clocks or ticks, noncanonical exact
  time, nonfinite state, hidden tails, reserved fields, and output aliases reject
  atomically.

## Verification

- Native C/C++ suite: 133/133 passed.
- Focused ABI v130 verifier: all nine gates passed, including a separate discrete
  mismatch case and 24 atomic refusal cases.
- Installed package version 1.30.0 exposes ABI v130 to a strict C17 consumer.
- The installed ABI v130 header is byte-identical to the source header (SHA-256
  `D3184B465C232AD0C7DC5CC32DFC2623AE49BA9727454DDF7A27B47438DB65D4`).

Machine-readable evidence is in
`data/round-466-held-out-dynamics-prediction-audit.json`.

## Claim boundary

This is one exactly timed, declared-disjoint evaluation example. A declared partition
identifier is an auditable contract, not proof that data collection was truly
independent. One snapshot cannot establish IID sampling, future or simultaneous
coverage, uncertainty calibration, causal identification, model adequacy,
generalization, safety, hardware readiness, or execution authority.
