# Round 246 Plan: Conditional Spatial KKT Certification

Preserve Round 245 unchanged and attach regime-specific certificates:

- separation: impulse exactly zero and normal dual velocity nonnegative;
- zero friction: normal complementarity plus singleton tangent disk
  `lambda_t=0`;
- stick: `alpha=0`, tangent stationarity, and disk interior feasibility;
- slip: `alpha>0`, tangent stationarity, and disk-boundary saturation.

Do not report the stick/slip KKT residual as applicable to separation or the
zero-radius singleton disk. Independently compare slip objective values with a
dense deterministic angular boundary oracle. Require population coverage, bounded
conditional residuals, exact regime feasibility, independent objective dominance,
rotation/scalar invariance, replay, refusal, and nongranting authority.

This repairs optimality semantics for the supported single block-orthogonal 3D
contact. It does not add normal/tangent coupling, multiple contacts, persistence,
hardware, or execution authority.
