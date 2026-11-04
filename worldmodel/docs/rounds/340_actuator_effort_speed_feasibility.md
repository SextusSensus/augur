# Round 340: actuator effort-speed feasibility

## Result

Accepted: **PASS, 10/10 preregistered gates**.

The sealed artifact is
`data/round-340-actuator-effort-speed-feasibility.json`.

## Actuator certificate

ABI v10 maps required joint effort and velocity into signed actuator coordinates
with `r = motor_speed / joint_speed`. For motoring, motor effort is
`joint_effort/(r eta)`; for regeneration it is `eta joint_effort/r`. Thus motor
power minus joint power is the declared nonnegative mechanical loss in both
directions. Direct-drive, signed geared, and linear-actuator calculations agree
exactly with an independent analytic implementation.

The certificate evaluates continuous and peak effort, no-load speed, signed
piecewise-linear effort-speed envelopes, allowed motoring/regenerative quadrants,
and bounded peak exposure. It reports normalized margins, stable actuator/joint
and constraint witnesses, power flow, loss, and caller-owned next exposure state.
The outcome suite covers continuous pass, peak-only pass, peak fail, overspeed,
and prohibited quadrant. Envelope knots, both effort signs, both speed signs,
`+/- epsilon`, zero speed, and the zero-effort no-load endpoint pass with zero
observed interpolation error. Peak exposure is exactly `0.5 s` under both single
and partitioned streams and fails at `0.500001 s`.

Two initial sealed runs failed gate 4 because the independent verifier first
confused speed sign with effort-envelope sign, then expected ratio one at the
zero-limit/zero-effort no-load endpoint where the defined ratio is zero. These
were verifier defects, not altered model thresholds; both failures were retained
during diagnosis and the corrected full suite was rerun cleanly.

ABI-v10 model/request/observation/state/result/summary sizes are
`296 / 48 / 48 / 40 / 136 / 88` bytes. Ten malformed-input cases preserve all
caller-owned outputs. Sampled median/p99 is `5.45 / 8.901 us`; this is not WCET.

## Claim boundary

This establishes analytic effort-speed-envelope and bounded peak-exposure
feasibility for declared actuator parameters. It does not establish winding or
drive temperature, current/voltage feasibility, battery/bus sag, current-loop
dynamics, backlash/compliance, parameter truth, tracking, hardware safety,
deployment, or authority. It remains proposal-only and runtime/hardware/execution
false. Composition with Rounds 338-339 is currently by stable candidate,
trajectory, joint, and actuator identities; one atomic end-to-end native
certificate transaction has not yet been demonstrated.
