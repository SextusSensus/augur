# Round 443 result: robust calibrated axis transform

## Result

PASS. ABI v107 applies a caller-declared positive-gain affine transform

\[
y_i=g_i x_i+b_i,\qquad g_i>0,
\]

to every value and bound in a valid ABI v106 mapped proposal. Source units must match
ABI v106 exactly; target units must be compatible with the action mode. The complete
mapping, candidate, embodiment, action-space, context, and live-state lineage is
content-bound.

Because gains are positive, interval order is preserved:

\[
[\ell_i,h_i]\mapsto[g_i\ell_i+b_i,g_i h_i+b_i].
\]

The implementation evaluates transforms with fused multiply-add and explicitly ensures
the resulting interval contains the transformed value. Normalized target intervals must
remain entirely within \([0,1]\).

## Verified gates

- identity, scale-only, offset-only, and combined transforms for all four action modes;
- exact transformed values and monotone containing bounds;
- complete target-axis coverage, source-unit equality, compatible target units,
  positive finite gains, finite offsets/outputs, and zero tails;
- normalized target-range enforcement;
- structurally empty upstream abstention;
- stale identities, mixed embodiment/action spaces, incomplete calibration, invalid
  units, zero/negative/nonfinite gains, nonfinite offsets or outputs, hidden tails,
  malformed parents, and aliases reject atomically;
- deterministic C17 ABI v107, package 1.7.0 metadata, and 110/110 native tests.

## Claim boundary

ABI v107 proves only that the declared affine calculation is internally consistent.
It does not prove that gains or offsets were physically measured, remain current, or
respect actuator rate, force, energy, dynamics, stability, or safety limits. Controller,
runtime, hardware, policy, safety, and execution authority remain false.

Evidence: `data/round-443-robust-calibrated-axis-transform.json`.

