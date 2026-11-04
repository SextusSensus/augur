# Round 264 Plan: Globally Passive Simultaneous Impact

Round 263 remains 9/10 because independent Newton restitution injects energy.
Round 264 preregisters a compression/expansion law on the same spatial graph.

First replace every contact restitution by zero and solve the Round 263 LCP for
compression impulse `lambda_c`. Let `z=A lambda_c` and compression post velocity
`u_c=u+z>=0`. For requested global restitution `e in [0,1]`, propose
`alpha_target=1+e`. To prevent expansion-induced recollision, set

`alpha=max(1,min(alpha_target,min_i{-u_i/z_i : z_i<0}))`.

Numerical ratios below one beyond tolerance cause fail-closed abstention. Apply
`lambda=alpha lambda_c`. Then post velocity is `u+alpha z>=0`. Compression
complementarity gives `u^T lambda_c=-lambda_c^T A lambda_c`, hence

`Delta T=0.5 alpha(alpha-2) lambda_c^T A lambda_c<=0`.

The achieved global restitution is `alpha-1`; it may be below the request when a
coupled inactive contact limits expansion. Record target, achieved value, cap,
limiting contacts, compression and final states.

Preregister single-contact and block-independent reductions, the same 500-graph
Round 263 seed, exact compression complementarity, final nonpenetration, analytic
energy identity and passivity, observation of uncapped and capped expansions,
independent compression-QP agreement, internal wrench cancellation, contact/body/
world equivariance, redundant-contact stability, replay, mode-budget/refusal/work
accounting, and nongranting output. Simultaneous friction remains unsupported.
