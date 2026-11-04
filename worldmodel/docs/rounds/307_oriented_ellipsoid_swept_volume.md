# Round 307: oriented-ellipsoid swept-volume safety

## Result

**PASS — 10/10 sealed gates. Fixed-orientation ellipsoid safety is accepted.**

The reasoner exactly minimizes the oriented-ellipsoid quadratic along each
scenario's complete relative-motion segment. Axis inflation conservatively
includes robot radius, margin, center/velocity covariance, and extent uncertainty.

Analytic interior and endpoint minima pass, including a collision between safe
endpoints. A near ellipsoid filters the unconstrained action to `force_+10`.
All 120 physical rollout decisions remain feasible and safe. Action/order replay
and physical frame covariance pass with zero wrench error.

Directional geometry is materially less conservative: a long-thin obstacle
admits safe `force_+00`, while its circumscribed sphere incorrectly declares the
initial state unsafe. This improves usefulness without weakening the certificate.

This accepts declared fixed-orientation ellipsoid beliefs only. Estimating their
orientation and axes, rotating-obstacle sweeps, arbitrary convex/nonconvex shapes,
occlusion completeness, latency robustness, hardware safety, and authority remain
open.
