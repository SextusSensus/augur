# Round 484: current-time persistence-qualified action join

## Result

PASS. ABI v148 binds an admitted ABI v147 action/evidence join to an ABI v126 exact
current-time freshness certificate. Candidate, physical context, live state, clock,
typed channels, proposed values, and feasible bounds must refer to the same proposal.

The focused current proposal has:

| Quantity | Exact value |
|---|---:|
| candidate ID | 20001 |
| clock-domain ID | 17 |
| elapsed ticks | 5 |
| clock scale | 1 second / 10 ticks |
| age | 1/2 second |
| maximum permitted age | 1/2 second |

The inclusive boundary passes exactly. A six-tick age reduces to `3/5` second and
abstains as expired. Separate fixtures distinguish upstream-action abstention, clock
mismatch, expiration, and unavailable freshness.

## Verification

- Native C/C++ suite: 151/151 passed.
- Focused ABI v148 verifier: all nine gates passed.
- ABI v147 and ABI v126 certificates and summaries are independently validated and
  content-bound.
- Exact rational age is recomputed from ticks and the reduced clock scale.
- Candidate, context, state, embodiment, action space, axes, units, values, and bounds
  agree across both inputs before a current proposal is emitted.
- Crossed candidates, altered ages, nonfinite values, hidden channels, changed
  summaries, reserved fields, and aliases reject atomically.
- Repeated evaluation is byte-deterministic.
- Installed package version 1.48.0 exposes ABI v148.
- An independent installed-package C consumer configured, compiled, linked, and ran.
- Installed and source ABI v148 headers are byte-identical (SHA-256
  `7C9BF0F546D6546FA69A566E160DF3D818B2ADCE69CFC63ED0E97A68E12E6AD1`).

Machine-readable evidence is in
`data/round-484-current-time-persistence-qualified-action-join.json`.

## Claim boundary

Current means current only under the supplied exact clock observation, scale, and age
policy. Observation authenticity, oscillator truth, minimax optimality, safety,
controller authority, hardware approval, and execution authority remain unproven and
denied.

