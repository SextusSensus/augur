# Round 265 Plan: Full-Velocity Passive Simultaneous Impact

Round 264 fails because clamped compression demand omits separating velocities.
Round 265 preregisters a fresh graph assembly and the correct inelastic projection

`0<=lambda_c perpendicular to A lambda_c+u>=0`,

equivalently LCP demand `d=-u` for every contact. Thus

`u^T lambda_c=-lambda_c^T A lambda_c`.

Let `z=A lambda_c`, request `alpha_target=1+e`, and cap expansion using every
component with `z_i<0`:

`alpha=min(alpha_target,min_i(-u_i/z_i))`, constrained to `[1,2]`.

Then `u+alpha z>=0`. With `lambda=alpha lambda_c`, total kinetic change is

`Delta T=0.5 alpha(alpha-2) lambda_c^T A lambda_c<=0`.

Compression-active contacts achieve restitution `alpha-1`; inactive contacts may
limit the requested global restitution to prevent recollision. Reconstruct body
velocity jumps and internal point wrenches directly from the new Jacobian.

Preregister single and independent-pair reductions, the same 500-graph family,
full compression complementarity, final nonpenetration, achieved active
restitution, direct/analytic energy identity and passivity, removal of Round
263/264 energy injection, observation of capped and uncapped expansions,
independent compression-QP agreement, internal wrench cancellation, contact/body/
world equivariance, redundant stability, replay, mode budget/refusal/accounting,
and nongranting output. Simultaneous friction remains outside scope.
