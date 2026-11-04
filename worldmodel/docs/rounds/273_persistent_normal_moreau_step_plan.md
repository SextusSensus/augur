# Round 273 Plan: Persistent Normal Moreau Step

Round 272 needs solved persistent normal loads and a body transition. Round 273
preregisters a first-order frozen-configuration Moreau time step for frictionless
normal contact. It does not sequentially apply tangent traction, because that can
invalidate normal feasibility under coupled mobility.

At the current configuration assemble normal Jacobian `J`, block inverse mass
`M^-1`, generalized velocity `q`, external generalized force `F`, and explicit
body-frame gyroscopic term `C`. Compute

`q_free=q+dt M^-1(F-C)`.

For supplied nonnegative gaps `g`, solve

`0<=lambda perpendicular to J q_free + g/dt +
 J M^-1 J^T lambda >=0`.

Then `q_1=q_free+M^-1 J^T lambda`, `g_1=g+dt Jq_1`, and
`N=lambda/dt`. Dynamic body-body contacts receive equal/opposite impulses;
`body_b=-1` denotes an immovable world support and records the environment
reaction. Advance translation and rotation semi-implicitly with `q_1` using the
accepted expansion-backed pose update.

The contact kinetic-energy change is
`(Jq_free)^T lambda+0.5 lambda^T A lambda<=0`, because active constraints include
the nonnegative gap term. This is a frozen-J first-order nonsmooth step, not an
exact continuous trajectory.

Preregister analytic one/two/three-body supported weight stacks; 500 random
body/contact populations through eight contacts; complementarity, gap
nonpenetration, contact-stage passivity, generalized momentum balance, internal
wrench/environment reaction accounting, no-contact constant-force first-order
convergence, zero-gap reduction to the accepted inelastic projection, contact/
body/world equivariance, replay, exact mode budget and safe abstention, invalid
geometry refusal, manifold preservation, and nongranting authority.

Tangential traction integration, changing-J geometric gap recomputation, CCD,
higher-order nonsmooth accuracy, joints, hardware safety, and execution authority
remain outside scope.
