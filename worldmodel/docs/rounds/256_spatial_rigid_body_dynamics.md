# Round 256: Spatial Rigid-Body Wrench Dynamics

Result: **PASS**, 10/10 gates.

The system now advances one free spatial rigid body from world-frame force and
linear impulse plus body-frame torque and angular impulse. Translation and the
body Euler equation use implicit midpoint mechanics; accepted expansion-backed
pose state carries the resulting midpoint velocities. Newton exhaustion produces
no next state.

Spherical analytic velocity, constant-force trajectory, and pure wrench-impulse
tests pass. Across 500 random full-SPD inertias, maximum linear momentum residual
is `1.55e-15`, rotational equation residual is `9.56e-13`, and total discrete
energy-work residual is `3.71e-13`; Newton requires at most four iterations. An
asymmetric torque-free body preserves rotational energy to `2.34e-13` over 1,000
steps. Frame equivariance, replay, provenance, refusal, and nongranting pass.

This is one free body. Articulated and multi-body constraints, collision-event
generation, learned action selection, hardware safety, and execution authority
remain unsupported.
