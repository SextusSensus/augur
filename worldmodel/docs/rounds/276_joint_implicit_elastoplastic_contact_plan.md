# Round 276 Plan: Joint Implicit Elastoplastic Contact

Round 275 rejects sequential normal/tangent integration. Round 276 preregisters a
joint backward-Euler solve at frozen contact geometry.

For each normal active set under an explicit `2^m` mode budget, solve unknown
active normal impulses `lambda` and all two-coordinate elastic tangent states `e`:

`v_1=v_free+M^-1(J_n^T lambda-dt B^T K e)`,

`(J_n v_1+g/dt)_active=0`,

`e_i=Proj_{||e||<=mu_i lambda_i/(dt k_i)}
 (transport(e_i^k)+dt B_i v_1)`.

Inactive normal impulses are zero. Require inactive normal residuals nonnegative,
normal complementarity, radial-return residual, final gaps, Coulomb/tangency,
and generalized momentum before selecting a deterministic minimum-residual,
minimum-energy candidate. No partial candidate is returned on mode-budget or
certificate failure.

Let `Delta v=v_1-v_free`, `Delta U` be stored elastic-energy change, and `D` the
radial-return constitutive dissipation. Dotting endpoint momentum with `v_1`
gives the certificate

`Delta T+Delta U = -0.5 Delta v^T M Delta v
 -lambda^T g/dt-D <=0`.

Preregister exact frictionless reduction to Round 274, exact one-contact Hookean
stick and Coulomb slip, fixed-world supported friction, prior-memory transport,
500 coupled full-inertia populations through five contacts, recovery of every
Round 275 penetration/energy fixture in a matched diagnostic subset, normal/
radial/gap/cone/momentum/energy certificates, observed separation/stick/slip/
zero-friction, contact/body/world equivariance, deterministic replay, mode-budget
abstention, invalid/antipodal refusal, pose manifold preservation, and nongranting
authority.

The bounded active-set/nonlinear implementation does not claim large-contact
scaling, changing-J geometry, higher-order nonsmooth accuracy, contact discovery,
hardware safety, or execution authority.
