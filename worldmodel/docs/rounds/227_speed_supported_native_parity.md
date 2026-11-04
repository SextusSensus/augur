# Round 227: Speed-Supported Native Parity

Result: **FAIL**, 9/10 gates.

The source-frozen support contract is operationally useful. Across 120 source and
180 disjoint evaluation impacts, 133 supported cases keep normal/full impulse and
surface-speed error below the `0.5%` target; maxima are `0.4643%`, `0.4643%`, and
`0.4503%`. Forty-seven unsupported cases expose no parity record. Support remains
nonvacuous at 91.67%, 78.33%, and 51.67% for 120, 240, and 480 Hz. Source residual
bounds cover evaluation, regimes are exact, and dispatch is deterministic.

The timestep-scaling gate fails. Residual speeds are `0.0012`, `0.0024`, and
`0.0048 m/s` at 120, 240, and 480 Hz: speed grows inversely with `dt`, while
`rho dt = 1e-5 m` is invariant. The calibrated support thresholds consequently
scale as `1/dt`, producing a preregistered ratio-spread failure of 16. This reveals
a per-step displacement resolution, not a directly timestep-proportional speed
floor. Round 228 must express the calibration dimensionally as displacement.

No physical prediction changes. This remains one PyBullet build and single-point
sphere contact, without probabilistic coverage, multi-contact parity, other
engines, real-time latency, hardware safety, or deployment authority.
