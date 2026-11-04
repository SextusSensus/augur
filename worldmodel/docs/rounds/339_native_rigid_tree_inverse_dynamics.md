# Round 339: native rigid-tree inverse dynamics

## Result

Accepted: **PASS, 10/10 preregistered gates**.

The sealed artifact is
`data/round-339-native-rigid-tree-inverse-dynamics.json`.

## Native dynamics result

ABI v9 implements fixed-capacity recursive Newton-Euler inverse dynamics for a
single declared rigid tree using body-frame spatial vectors ordered `[angular;
linear]`. Bodies carry stable identities, body-to-parent transforms, revolute,
prismatic, or fixed joint subspaces, mass, COM, and physically admissible COM
inertia. Inputs include `q`, `qdot`, `qddot`, gravity/base acceleration, and
bounded body-frame external wrenches. Fixed joints transmit wrench without
emitting generalized effort.

Single-prismatic and revolute-pendulum closed forms have exactly zero observed
error. A separately written double-precision spatial-algebra reference agrees
exactly on a mixed serial/branched fixture. The finite-difference kinetic-energy
power residual is `7.0469e-11`, and maximum acceleration/gravity/external-wrench
linearity error is `7.1054e-15`. Frame covariance, sibling permutation, stable
witnesses, deterministic output, and 14 topology/inertia/unit/capacity/alias
fail-without-write vectors pass.

ABI-v9 config/body/state/wrench/result/summary structures are
`112 / 328 / 48 / 80 / 88 / 64` bytes. Sampled evaluation median/p99 is
`6.7 / 11.401 us`; this is not WCET. The native source contains no dynamic
allocation and ABIs v1-v8 remain intact in the relocatable SDK test suite.

## Claim boundary

This establishes required generalized force or torque for the declared fixed-base
rigid tree, state, gravity, and external wrenches. It does not establish actuator
feasibility, motor/gearbox or thermal/electrical limits, floating-base contact
dynamics, flexible bodies, parameter identification, arbitrary trajectories,
middleware, WCET, hardware safety, deployment, or authority. The result remains
proposal-only, runtime-inactive, hardware-false, and execution-false.
