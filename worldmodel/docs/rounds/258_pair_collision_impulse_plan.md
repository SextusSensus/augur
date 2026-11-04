# Round 258 Plan: State-Derived Pair Collision Impulse

Round 257 composes internal impulses but receives them as evidence. Round 258
preregisters a frictionless point-impact law derived from two body states.

Let unit normal `n` point from body `b` toward body `a`, contact point be `c`,
world moment arms `r_i=c-p_i`, and world angular velocities `Omega_i=R_i omega_i`.
The pre-impact normal relative velocity is

`v_n = n^T[(v_a+Omega_a x r_a)-(v_b+Omega_b x r_b)]`.

With world inertias `I_wi=R_i I_i R_i^T`, define

`k_n=1/m_a+1/m_b+n^T[(I_wa^-1(r_a x n)) x r_a
                     +(I_wb^-1(r_b x n)) x r_b]`.

If `v_n>=0`, return exact separation and zero impulse. Otherwise, for restitution
`e in [0,1]`, set `j=-(1+e)v_n/k_n`, apply `P_a=j n`, `P_b=-j n`, and derive the
body angular impulses from the moment arms. The predicted velocity jump must obey
`v_n^+=-e v_n^-`. Kinetic change is

`Delta T=j v_n+0.5 j^2 k_n<=0`.

Preregister analytic central impacts, 1,000 random full-inertia restitution and
passivity cases, exact separation, pair reversal, world-frame and body-basis
equivariance, world-origin translation invariance, common mass/inertia scaling,
deterministic replay/nonmutation, malformed/degenerate refusal, explicit
Newton-third-law provenance, and nongranting output. This round assumes a contact
point/normal at impact; collision event detection and friction remain open.
