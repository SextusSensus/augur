# Round 34 Velocity-Identification Substrate Plan

Date preregistered: 2026-08-09  
Status: **preregistered before implementation or Round 34 result inspection**

## Question

Can a mechanism-balanced PyBullet dataset expose measurable, predictable
velocity evolution at the forecast boundary before another learned velocity
model is attempted?

## Protocol

Use the existing process-isolated Round 27 PyBullet bridge at fixed `1/240 s`.
Each episode performs settle, approach, contact pulse, one `1/60 s` diagnostic
coast, and one `0.1 s` forecast coast. The forecast starts after the diagnostic
coast while the object should still be moving.

Source fit, selection, and calibration each contain equal counts from friction
`[0.10, 0.30, 0.55, 0.80, 1.10]`; seeds are disjoint. An interpolation test
uses unseen friction `[0.20, 0.65, 0.95]`. No regime is held out selectively
from one source role.

## Physics baseline

Let `v_pulse` be velocity immediately after contact and `v_0` velocity after
the diagnostic coast of duration `dt`. Estimate vector acceleration

`a_hat = (v_0 - v_pulse) / dt`.

Predict `v_0 + a_hat * T` for the `T=0.1 s` forecast, but clamp the result to
zero if its projection along `v_0` reverses direction. This uses past measured
state and dimensional time only. Compare it with velocity persistence `v_0`.

## Support audit

Audit the four pre-forecast quantities `[speed_pulse, speed_0,
estimated_deceleration_magnitude, contact_impulse]`. Fit coordinate ranges on
source fit expanded by 5% of each nonzero span. At least 95% of selection and
calibration episodes must lie inside all ranges. Interpolation coverage is
reported separately and must be at least 80%.

## Frozen gates

1. exact PyBullet protocol, time steps, phase ordering, deterministic traces,
   finite states, persistent velocity, and no workspace/energy violation;
2. every source role contains exactly the same count per mechanism and all
   seeds are unique across roles;
3. at least 80% of every source role and interpolation test begin the forecast
   above `0.01 m/s`, with median boundary speed above `0.03 m/s`;
4. matched-seed median estimated deceleration is nondecreasing with friction,
   and low-to-high friction effect exceeds `0.05 m/s^2`;
5. source-fit range coverage is at least 95% for selection and calibration and
   interpolation coverage is at least 80%;
6. on calibration, the physics baseline improves velocity RMSE over persistence
   by at least 20%;
7. on interpolation test, the physics baseline improves velocity RMSE over
   persistence by at least 10%;
8. baseline inputs contain only pre-forecast telemetry and durations; no target,
   descriptor, regime label, or future contact enters prediction;
9. malformed phases, durations, nonfinite values, reversed time, invalid
   support bounds, target/descriptor injection, and simulator requests are
   refused;
10. dataset, support audit, baselines, effects, refusals, and evidence reproduce
    byte-identically in another process while Rounds 27 and 33 remain unchanged.

## Decision after the round

Only if all gates pass is another learned velocity model scientifically
justified on this substrate. Passing does not itself validate a learned model.

## Planned artifacts

- `src/velocity_substrate.py`;
- `configs/round34_velocity_substrate.json`;
- `experiments/34_velocity_substrate_harness.py`;
- `data/round-34-velocity-substrate.json`;
- `docs/rounds/34_velocity_identification_substrate.md`.
