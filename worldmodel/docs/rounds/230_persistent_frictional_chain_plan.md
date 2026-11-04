# Round 230 Plan: Persistent Frictional Contact Chain

Compose Round 229 with semi-implicit time stepping for `n` planar bodies in a
vertical contact chain: ground–body 0, body 0–1, ..., body `n-2`–`n-1`. State
contains body tangential/normal velocities, tangential positions, and one normal
gap per contact. For timestep `h`:

1. `v_f = v + h M^-1 f`;
2. build `A=J M^-1 J^T`;
3. set normal demand `d_n=-(J_n v_f + g/h)` and tangential demand
   `d_t=-J_t v_f`;
4. solve multi-contact Coulomb complementarity;
5. `v'=v_f+M^-1 J^T lambda`, `x'=x+h v'_t`,
`g'=g+h J_n v'_n`.

Numerical state-domain rule: if a converged solve leaves a negative raw gap no
larger than `2 h tolerance`, project it to zero and report the correction; any
larger negative gap abstains. This rule was added after the first recursive run
exposed an `8.82e-13 m` roundoff gap at `h=0.01`, before any outcome gate ran.

Require exact discrete momentum balance. For closed static stacks under gravity,
normal impulse at contact `i` must equal `h g` times total mass above it. A top
horizontal force below `mu m_top g` must stick and transmit through every lower
contact; a supercritical force must create top-interface slip with saturated
friction. A strong upward top force must open only the upper gap and remove its
normal/friction impulse.

Preregister gates across 1/2/4/8 bodies and three timesteps: static support and
force transmission; subcritical stick; supercritical slip; zero-friction limit;
causal lift-off; 200-step nonpenetration/complementarity; exact momentum; one-
second slip-velocity timestep consistency; tangential reflection; deterministic
replay; invalid state refusal; solver exhaustion no-state behavior; and nongranting
outputs.

This is an analytical planar chain with exact state and force inputs. It does not
establish arbitrary contact graphs, contact detection from sensors, 3D friction,
deformation, learned forces, goal-conditioned control, simulator-native persistent
parity, real-time latency, hardware safety, or deployment authority.
