# Round 246: Conditional Spatial KKT Certification

Result: **PASS**, 10/10 gates.

Round 245 remains unchanged. Optimality is now certified by regime: separation
uses unilateral complementarity; zero friction uses the singleton disk
`lambda_t=0`; stick uses interior stationarity with `alpha=0`; slip uses positive-
multiplier stationarity and disk-boundary saturation. Stick/slip KKT residuals are
not misapplied to inactive or singleton regimes.

Across 1,000 cases, counts are 513 separation, 27 zero friction, 44 stick, and 416
slip. Maximum applicable KKT residual is `3.58e-15`; maximum inactive-regime
feasibility residual `2.22e-16`. Every slip solution matches or improves on an
independent 8,192-angle boundary oracle, with maximum signed objective gap
`-2.83e-13`. Passivity, replay, coupling refusal, and nongranting gates pass.

This repairs optimality semantics for one block-orthogonal 3D point contact. It
does not add normal/tangent coupling, multiple spatial contacts, persistence,
hardware safety, or execution authority.
