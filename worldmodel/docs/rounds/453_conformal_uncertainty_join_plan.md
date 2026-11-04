# Round 453 preregistration: conformal uncertainty join

## Objective

Replace ABI v115's ungrounded per-channel error bounds with a finite set of calibrated
ABI v116 bound receipts. Require exactly one receipt for every ABI v115 axis, match
source type, embodiment, action space, axis, and unit, then reconstruct symmetric bounds
\([-q_i,q_i]\) and recompute the robust-within, ambiguous, or robust-outside result.

## Preregistered gates

1. join one calibrated receipt per channel with no duplicates, omissions, or extras;
2. reproduce robust-within, exact-boundary, ambiguous, and robust-outside classifications;
3. preserve telemetry, residual, source, device/session/sequence, candidate, body,
   action-space, clock, axis, and unit lineage;
4. abstain if ABI v115 or any required ABI v116 receipt abstains;
5. reject stale identities, mixed datasets/splits/sensors/sources/bodies/spaces, duplicate
   axes, unit mismatches, malformed receipts, overflow, hidden tails, and aliases;
6. expose deterministic C17 ABI v117 without claiming exchangeability, universal
   coverage, sensor truth, controller/runtime authority, hardware approval, or execution.

## Claim boundary

Passing will prove that ABI v115 interval reasoning uses the supplied conformal bounds
with complete axis lineage. Its statistical interpretation still depends on the
declared calibration data and exchangeability assumptions.
