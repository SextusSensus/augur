# Round 263 Plan: Simultaneous Frictionless Impact Graph

Round 258 solves one pair. Round 263 preregisters a simultaneous normal-impact
graph over several spatial bodies and supplied point/normal contacts.

Stack generalized body velocities `q_i=(v_i,omega_i)` in world/body convention.
For contact `(a,b,c,n)` with normal from `b` to `a`, its Jacobian blocks are

`J_ia=[n, R_a^T((c-p_a) x n)]`,

`J_ib=[-n, -R_b^T((c-p_b) x n)]`.

With block inverse mass/inertia `M^-1`, form `u=Jq`, `A=JM^-1J^T`, and
`d_i=-(1+e_i)min(u_i,0)`. Solve exactly by active-set enumeration:

`0<=lambda perpendicular to A lambda-d>=0`.

Active approaching contacts must satisfy `u_i^+=-e_i u_i`; all post-impact normal
velocities must be nonnegative. Accumulate equal-and-opposite linear/angular
impulses for every body. Before enumeration, require `2^contacts<=mode_budget`;
otherwise abstain with no impulses.

Preregister single-contact Round 258 reduction, block-independent reduction,
500 random graphs through eight contacts, complementarity/restitution,
post-impact nonpenetration, total internal wrench cancellation, total kinetic
passivity, independent convex-QP objective comparison, contact/body permutation
and world-frame equivariance, deterministic replay, redundant-contact behavior,
mode-budget and malformed refusal, exact work accounting, and nongranting output.
Important risk: simultaneous Newton restitution can satisfy contact equations yet
increase global kinetic energy. Preserve that result if observed.
