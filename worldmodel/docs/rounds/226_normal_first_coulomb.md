# Round 226: Normal-First Coulomb Impact

Result: **FAIL**, 9/11 gates; the physical repair passes while global native
numerical parity remains rejected.

Normal impulse is now solved from unilateral normal dynamics before tangential
maximum dissipation is clipped by `mu lambda_n`. Across 1,000 arbitrary separating
states, impulse is exactly zero even under extreme tangential velocity. The old
joint cone objective produces false normal impulse as large as `17.3967 N s` on
the same states. On the unchanged 180-case Round 225 population, model and native
separation/stick/slip classification both reach 100%. Passivity, reflection,
stick cancellation, slip saturation, corruption refusal, cleanup, and normalized
timestep variation all pass.

The preregistered `0.5%` native impulse and surface-speed bounds fail at `1.1588%`.
PyBullet leaves an approximately fixed `0.0024 m/s` closing velocity at 240 Hz;
its relative effect grows for the population's lowest impact speeds. The physical
model must not absorb that engine-specific bias. A support-aware parity statement
should condition on speed/resolution and report absolute as well as relative error.

The repair is limited to diagonal single-contact sphere impact. Coupled normal LCP
plus friction, persistent contact, general shapes, other engines, real-time
control, hardware safety, and deployment remain unresolved.
