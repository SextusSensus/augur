# Round 451 result: measurement-uncertainty envelope

## Result

PASS. ABI v115 propagates each observed ABI v114 residual (e_i) through declared
measurement-error bounds \([b_i^-,b_i^+]\):

\[
E_i=[e_i-b_i^+,\;e_i-b_i^-].
\]

Each channel is classified as robustly within tolerance, ambiguous, or robustly outside
tolerance. Aggregate status prioritizes robust-outside evidence, then ambiguity, then
robust-within. An upstream residual abstention produces no interval channels.

## Verified gates

- zero-width, asymmetric-bias, exact-boundary, robust-within, ambiguous, and
  robust-outside cases;
- exact residual identity and preservation of telemetry/source/device/session/sequence,
  candidate, embodiment, action-space, clock, axis, and unit lineage;
- finite ordered error bounds, finite interval arithmetic, and canonical zero tails;
- atomic rejection of inverted or nonfinite bounds, stale identities, incomplete
  shapes, overflow, malformed receipts, hidden tails, reserved data, and aliases;
- deterministic C17 ABI v115, package 1.15.0 metadata, and 118/118 native tests.

## Coverage boundary

The interval propagation is exact under the supplied bounds. ABI v115 does not show that
those bounds have empirical or probabilistic coverage, that sensors are calibrated, or
that telemetry is authentic. Controller, runtime, hardware, execution, policy, and
safety authority remain false.

Evidence: `data/round-451-measurement-uncertainty-envelope.json`.

