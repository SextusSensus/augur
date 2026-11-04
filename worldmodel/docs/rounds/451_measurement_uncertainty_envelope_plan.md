# Round 451 preregistration: measurement-uncertainty envelope

## Objective

Replace point-only tracking interpretation with a bounded measurement-error model. For
each channel, accept declared finite lower and upper measurement-error bounds
\([b_i^-,b_i^+]\) and propagate the observed residual (e_i) to the possible true
tracking-residual interval

\[
E_i=[e_i-b_i^+,\;e_i-b_i^-].
\]

Classify a channel as robustly within tolerance only when every value in (E_i) lies in
\([-\tau_i,\tau_i]\). This is interval reasoning, not probabilistic calibration.

## Preregistered gates

1. reproduce zero-width, asymmetric-bias, exact-boundary, robust-within, ambiguous, and
   robust-outside cases;
2. content-bind ABI v114 and preserve complete telemetry lineage;
3. require finite ordered error bounds with canonical zero tails;
4. abstain on ABI v114 abstention and publish no intervals;
5. reject stale identities, inverted/nonfinite bounds, overflow, mixed channels,
   malformed receipts, hidden tails, reserved data, and aliases atomically;
6. expose deterministic C17 ABI v115 with no claim of statistical coverage, sensor
   calibration, causality, controller/runtime authority, hardware approval, or execution.

## Claim boundary

Passing will establish deterministic interval propagation under supplied error bounds.
It will not show that those bounds have empirical coverage, authenticate the producer,
prove physical tracking, certify safety, or authorize future commands.
