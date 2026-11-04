# Round 319: sensor-derived angular-jerk episode maxima

## Result

Accepted: **PASS, 10/10 preregistered gates**.

The sealed artifact is `data/round-319-sensor-derived-angular-jerk.json`.

## Method

Timestamped orientations are split into contiguous observed segments. Each valid
segment chooses its first orientation as a chart reference, maps relative
rotations through the `SO(3)` logarithm, and fits the actual relative timestamps
against `[t, t^2/2, t^3/6]`. The third vector coefficient is angular jerk.

A declared geodesic orientation-error bound is propagated through the third row
of the pseudoinverse using its L1 operator norm. The episode score is the maximum
point jerk norm plus this propagated error. It is rounded upward into Round 318's
integer jerk quanta.

## Evidence

- Positive and negative cubic jerk errors: `1.71e-15 rad/s^3`.
- Zero-jerk residual: `1.18e-14 rad/s^3`.
- Global-frame vector covariance error: `7.69e-14 rad/s^3`.
- Injected-noise point error / propagated bound: `0.85477 / 2.27323 rad/s^3`.
- Two separated observation segments produce two fits with no window crossing
  the missed observation.
- Short, rank-deficient, chart-invalid, and nonmonotone inputs abstain or reject.
- A `10.2` score rounds upward to `11` quanta.
- A fast synthetic sensor sequence produces `9,500,001` quanta and that exact
  integer reaches Round 318 calibration/dispatch unchanged.

## Claim boundary

This establishes conservative synthetic sensor-derived jerk maxima for the
declared bounded-noise orientation model. It does not establish the correctness
of real sensor-noise bounds, partial-view orientation estimates, exchangeability,
hardware safety, runtime activation, or authority.

