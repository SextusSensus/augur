# Round 355: bounded asynchronous contact evidence

## Result

Accepted: **PASS, 10/10 sealed gates**. Canonical evidence is
`data/round-355-bounded-asynchronous-contact-evidence.json`.

## Transport boundary

ABI v25 transports typed capture-time contact intervals to one common epoch before
unchanged ABI-v24 fusion. A sensor timestamp with absolute clock-error bound defines
an elapsed-time interval. Contact-frame acceleration intervals then enclose horizon
velocity with interval multiplication and signed gap with

$$g(T)=g(t)+v_n(t)d+\tfrac12a_n d^2.$$

Only nonnegative, bounded ages are permitted. Arrival must follow the latest possible
capture and precede request time. The earliest possible capture must not precede the
caller-declared per-identity accepted-time watermark. The whole capture interval must
remain inside calibration validity, and transported widths must still satisfy ABI
v24's calibration limits.

## Evidence

The independent Python reference agrees with every endpoint, and exhaustive endpoint/
midpoint samples of admissible constant-acceleration trajectories remain enclosed.
Zero-age transport is exact identity; zero acceleration and clock error reduce exactly
to constant-velocity transport. Increasing clock and acceleration uncertainty never
shrinks an output interval. Nominal-age-only propagation fails the clock-endpoint
negative control, and a transported box crossing the impact threshold abstains.

Two sensors at nominal ages `0.001 s` and `0.002 s`, each with `0.0001 s` clock error,
transport to elapsed intervals `[0.0009,0.0011] s` and `[0.0019,0.0021] s`. A zero-
clock-error asynchronous fixture composes through ABI v24 and ABI v23 at maximum
physics residual approximately $9.203\times10^{-10}$. Solver, support, actuator,
thermal, and source failures retain atomic rollback.

Future, excessive-age, late-arrival, out-of-order, invalid-calibration, excessive-
width, and missing-model evidence abstains or fails without publication. Identity-
keyed permutations preserve results. Thirty-two replays are byte-identical; 128 host
samples have 7.6 microsecond median, 10.829 microsecond empirical p95, and 118.9
microsecond maximum, with no WCET claim. All 28 native ABI tests pass.

## Claim boundary

This establishes a finite conservative enclosure under caller-declared clock-error,
acceleration, calibration, and ordering bounds. It does not establish those bounds as
true, rotating-frame transport, nonlinear motion completeness, correlated-set
tightness, stochastic filtering, smoothing or out-of-sequence correction, perception
truth, calibration truth, real-time/WCET behavior, hardware safety, deployment, or
execution authority. The overall project remains incomplete.
