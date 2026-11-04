# Round 394: temporal channel-envelope validation

## Result

**PASS.** ABI v58 lifts calibrated channel intervals into a finite-duration,
piecewise-linear interval envelope and conservatively validates rate and acceleration.

## Evidence

- displacement uses the full initial and target intervals, divided by explicit duration;
- required rate and acceleration upper bounds are expanded outward by one ULP;
- supplied initial-rate intervals and terminal-rate requirements both affect acceleration;
- rate-limit or acceleration-limit violations yield abstention with no candidate;
- record storage permutation produces a byte-identical channel-ordered receipt;
- zero/nonfinite duration, malformed intervals, negative limits, missing/duplicate/unknown
  channels, wrong duration unit, and zero clock identity fail atomically;
- upstream calibration abstention propagates without reading temporal records;
- only interval trajectories are exposed—no driver message, actuator write, or authority;
- package 0.58 advertises ABI v58; native/C17 suite passes 61/61.

Implementation: `native/worldmodel_temporal_channel_envelope.cpp`. Verifier:
`experiments/394_temporal_channel_envelope_harness.py`. Machine receipt:
`data/round-394-temporal-channel-envelope.json`.

## Model disclosure

The temporal model is one piecewise-linear interval segment. Required transition velocity
is the displacement interval divided by duration. The acceleration bound conservatively
covers differences between that transition-rate interval and both the supplied initial
and terminal rate intervals. This is a kinematic envelope, not a controller trajectory.

## Claim boundary

ABI v58 does not model inertia, gravity, contacts, motor torque, tracking error,
interpolation inside a real controller, clock synchronization, collisions, device timing,
hardware approval, or execution authorization.

