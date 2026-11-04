# Round 212 Plan: Sustained Unilateral Contact Under Forcing

## Discrete mechanics

For height `q >= 0`, upward velocity `v`, mass `m`, upward force `F`, gravity
`g`, and step `h`, a learned free acceleration gives
`v_free = v + h a_theta(F/m,g)`. The contact projection is

`v_next = max(v_free, -q/h)`,

`lambda = m(v_next-v_free)`, `q_next=q+h v_next`.

Therefore `lambda >= 0`, `q_next >= 0`, and
`lambda q_next = 0`. Discrete momentum must satisfy
`m(v_next-v)=h(F-mg)+lambda`.

## Evidence design

Fit acceleration only on source masses, forces, gravities, and step sizes.
Evaluate recursive held-out episodes with disjoint values, including free flight,
impact, sustained support, and lift-off. Compare persistence and identical learned
free dynamics without projection. Audit static-contact invariance at step sizes
`0.04`, `0.02`, and `0.01` seconds and monotone outcomes under paired upward-force
interventions.

## Gates and boundary

Require lower held-out state RMSE than both baselines; complementarity and
momentum residuals at most `1e-10`; no penetration; exact sustained support;
monotone intervention response; step-size-invariant static contact; downward-load
impulse agreement; and an unprojected penetration failure. This analytical point
mass omits friction, deformation, impacts with restitution, multi-body sustained
contact, sensing, hardware, and deployment authority.
