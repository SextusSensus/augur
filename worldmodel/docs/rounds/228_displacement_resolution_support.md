# Round 228: Displacement-Resolution Native Support

Result: **PASS**, 11/11 gates.

PyBullet's native residual is calibrated as a dimensioned per-step displacement,
not a velocity. Across 120 source impacts at 120, 240, and 480 Hz,
`delta=|v_n after|dt` is `1e-5 m` with ratio spread `1+3.71e-13`. A 5% safety
margin freezes `delta_upper=1.05e-5 m`; the minimum supported closing speed is
`delta_upper/(0.005 dt)`.

On 180 new evaluation seeds, thresholds are `0.252`, `0.504`, and `1.008 m/s`
at 120, 240, and 480 Hz, with support fractions 91.67%, 78.33%, and 51.67%.
All 133 supported cases keep normal/full/surface parity error below `0.4643%`.
All 47 unsupported cases expose no parity record. Source bounds cover new residual
displacements, regimes are exact, threshold times timestep is exactly invariant,
dispatch is deterministic, and outputs remain nongranting.

The normal-first physical prediction is unchanged. This is deterministic support
for one PyBullet build/settings, not probabilistic coverage, multi-contact parity,
another engine, real-time latency, hardware safety, or deployment authority.
