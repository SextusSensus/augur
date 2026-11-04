# Round 210 Plan: Conservation-Constrained Collision Dynamics

## System

For planar bodies `a,b`, unit normal `n`, tangent `t`, masses `m_a,m_b`, and
pre-impact relative velocity `v_r = v_a-v_b`, contact occurs only when
`c = v_r dot n > 0` and the closing distance over `dt` reaches the gap.
The learned model predicts normal and unconstrained tangential impulse factors;
the transition layer enforces

`J_n >= 0`, `|J_t| <= mu J_n`,

`v_a' = v_a - (J_n n + J_t t)/m_a`,

`v_b' = v_b + (J_n n + J_t t)/m_b`.

The exact target additionally obeys Newton restitution
`(v_a'-v_b') dot n = -e c`. Noncontact has exactly zero impulse and unchanged
velocity. These equations guarantee total linear momentum conservation by
construction.

## Held-out benchmark

Fit only source mass, restitution, and friction grids. Evaluate once on disjoint
interior and extrapolating values with new velocities, gaps, normals, and both
contact regimes. Compare with persistence and an unconstrained direct
state-delta ridge model trained on the same source cases.

## Gates

The constrained model must beat both baselines in held-out joint velocity RMSE,
have exact contact classification, maximum momentum/restitution/cone residual at
most `1e-10`, exact noncontact complementarity, no kinetic-energy creation, and
rotation/reflection equivariance at `1e-10`. Removing the projection must expose
a conservation violation. No runtime or hardware authority follows.

## Boundary

This is deterministic analytical two-body impact data, not PyBullet, deformable
contact, sustained contact, gravity, actuation, sensor noise, or hardware.
