# Round 341: actuator thermal-electrical state

## Result

Accepted: **PASS, 10/10 preregistered gates**.

The sealed artifact is
`data/round-341-actuator-thermal-electrical-state.json`.

## Electrothermal certificate

ABI v11 uses `effort = k current` and `back_EMF = k speed`, giving the exact
identity `voltage current = effort speed + current^2 resistance`. Resistance is
adjusted from the prior winding temperature by a declared linear coefficient;
current and required voltage are checked against actuator and bus bounds.

Thermal propagation supports an exact single-node reduction and a passive
two-node winding/case RC model. For constant heat over a transition, the two-node
state advances through an analytic 2x2 matrix exponential. Ambient heat is
computed from an independent analytic temperature integral, so the thermal-energy
residual is not constructed by rearranging the balance equation. Temperature
margins use absolute Kelvin ratios while state and bounds remain in Celsius.

Stall, no-load, motoring, regeneration, and linear-actuator electrical cases have
zero observed analytic error. The single-node solution and its `2000 s`
equilibrium have zero observed error. The two-node state differs by at most
`1.3945e-6 C` from an independent 300,000-step integration. Maximum energy-
balance residual is `7.3896e-13`, and constant-resistance subdivision error is
`7.1054e-14 C`. Passive cooling respects the coupled-system maximum principle and
reduces total excess stored energy.

Three initial sealed runs failed before acceptance. They exposed an invalid
voltage-failure fixture, the distinction between frozen temperature-dependent
resistance and exact constant-resistance subdivision, and the false assumption
that every node of a passive coupled thermal network must cool monotonically. A
cooler case may initially warm while accepting energy from a hotter winding.
Corrected gates test voltage physics, the applicable semigroup identity, convex
temperature bounds, and decreasing total excess energy. Native feasibility
thresholds were not relaxed.

ABI-v11 model/bus/request/input/state/result/summary sizes are
`144 / 32 / 48 / 56 / 48 / 184 / 88` bytes. Eighteen nonphysical, unit, time,
identity, bus, capacity, and alias vectors fail without modifying caller-owned
outputs. Sampled median/p99 is `5.7 / 8.601 us`; this is not WCET.

## Claim boundary

This establishes electrical and lumped electrothermal feasibility under declared
parameters, constant transition inputs, and bounded bus voltage. Temperature-
dependent resistance is frozen from the prior temperature within each transition.
It does not establish parameter truth, inverter/current-loop behavior, shared-bus
coupling, battery state, spatial temperature gradients, aging, sensor truth,
tracking, hardware safety, deployment, or authority. It remains proposal-only and
runtime/hardware/execution false.
