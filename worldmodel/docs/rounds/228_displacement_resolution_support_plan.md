# Round 228 Plan: Displacement-Resolution Native Support

Correct Round 227's dimensional hypothesis. For each source impact compute the
per-step residual displacement `delta=|v_n after| dt` in metres. Freeze one global
bound `delta_upper=1.05 max delta` across 120/240/480 Hz. For target relative error
`eta=0.005`, parity is supported only when

`|v_n before| >= delta_upper/(eta dt)`.

Reuse the Round 227 source role but open 180 new evaluation cases with distinct
seeds. Require source `delta` invariance within 1%, all supported impulse/surface
errors at most `eta`, at least 50% support per timestep, all unsupported cases to
withhold parity records, exact regime classification, inverse-timestep threshold
scaling within 1%, deterministic dispatch, invalid-unit/timestep refusal, and
nongranting output.

This engine-resolution contract remains deterministic and build-specific. It is
not a physical correction, probabilistic guarantee, multi-contact result, other-
engine transfer, real-time claim, hardware safety, or deployment authority.
