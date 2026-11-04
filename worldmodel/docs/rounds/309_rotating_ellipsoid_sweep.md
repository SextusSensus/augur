# Round 309: rotating-ellipsoid swept-volume safety

## Result

**PASS — 10/10 sealed gates. Constant-angular-velocity ellipsoid safety is accepted.**

Each control interval is divided into time slices. At every midpoint, the
ellipsoid is rotated by the exponential map and inflated by a Hausdorff bound
covering all orientations in that slice. Exact relative-segment quadratic
minimization then certifies every scenario, obstacle, and slice.

Zero angular velocity reduces to the fixed-orientation result. Rotational
uncertainty is monotonic. Slice margins converge from `47.34196` at four slices
to `47.53070` at 32 slices. All 120 physical decisions remain safe and feasible,
with exact geometry-work accounting and zero physical-wrench frame error.

In the key counterexample, a frozen long-axis model permits an action while the
obstacle rotates 90 degrees through the robot during the interval. The rotating
enclosure correctly abstains.

This accepts constant-angular-velocity ellipsoid beliefs over one interval. It
does not establish angular acceleration, deforming/nonconvex shapes, partial-view
rotation estimation, long-horizon prediction, latency robustness, hardware
safety, or execution authority.
