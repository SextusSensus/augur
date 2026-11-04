# Round 275 Plan: Sequential Elastoplastic-Moreau Audit

Rounds 272 and 274 accept a passive tangent constitutive law and a passive
persistent normal step separately. Round 275 preregisters their direct sequential
composition and explicitly risks rejection under normal-tangent cross mobility.

Run the Moreau normal step to obtain `q_n`, `lambda_n`, `N=lambda_n/dt`, and
normal-feasible gaps. At the same frozen contact geometry, compute post-normal
tangent displacement increments `Delta s=dt B q_n`. Run the elastoplastic radial
return with `N`, obtaining traction `t`; apply tangent impulse `y=dt t`:

`q_1=q_n+M^-1 B^T y`.

Recompute final gaps `g_1=g+dt J_n q_1`, rather than reusing the normal-only gaps.
Record tangent-stage kinetic work, elastic-energy change, constitutive dissipation,
and the combined kinetic-plus-stored energy balance. Do not cap, repair, or
reoptimize the sequential result in this audit.

Preregister zero-friction/zero-increment reductions; 1,000 random full-inertia
graphs through eight contacts with forced off-center coupling; child normal and
constitutive certificates; final graph nonpenetration under `2e-8`; Coulomb and
tangency; combined energy increase under `2e-8`; internal wrench/momentum
accounting; contact/body/world equivariance; replay/refusal/mode accounting; and
nongranting authority.

If final gaps or combined energy fail, preserve the negative result and require a
joint normal-tangent solve. This audit does not claim geometric identity tracking,
changing-J integration, higher order, hardware safety, or execution authority.
