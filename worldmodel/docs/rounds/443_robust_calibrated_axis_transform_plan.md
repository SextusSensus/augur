# Round 443 preregistration: robust calibrated axis transform

## Objective

Apply a caller-declared per-axis affine calibration to an ABI v106 mapped proposal:

\[
y_i=g_i x_i+b_i,
\]

with strictly positive finite gain \(g_i\). Transform values and interval bounds, bind
source and target unit kinds, and preserve complete ABI v106 lineage. This stage remains
a mathematical proposal and does not contact hardware.

## Preregistered gates

1. reproduce identity, scale, offset, and combined affine transforms for every mode;
2. transform bounds monotonically and contain the transformed value exactly;
3. require complete unique target-axis coverage, finite positive gains, finite offsets,
   declared source units matching ABI v106, valid target units, and zero tails;
4. require normalized target channels to remain within \([0,1]\);
5. abstain structurally on upstream abstention;
6. reject stale identities, mixed schemas/embodiments/action spaces, invalid units,
   nonpositive/nonfinite gains, nonfinite outputs, hidden data, and aliases atomically;
7. expose deterministic C17 ABI v107 with no controller, runtime, hardware, safety,
   policy, or execution authority.

## Claim boundary

Passing will establish declared affine coordinate/unit conversion. It will not establish
that calibration parameters were measured correctly, remain current, fit actuator
dynamics, guarantee stability or safety, or authorize hardware communication.
