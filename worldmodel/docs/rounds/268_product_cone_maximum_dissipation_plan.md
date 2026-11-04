# Round 268 Plan: Product-Cone Maximum Dissipation

Round 267 minimizes frictional energy only along one shared slip ray. Round 268
preregisters the full independent tangent-vector problem after the accepted
passive normal stage.

Choose an orthonormal tangent basis `T_i in R^(3x2)` per contact and stack tangent
coordinates `x`. With tangent Jacobian `B`, post-normal velocity `q_n`, mobility
`W=B M^-1 B^T`, slip `g=B q_n`, normal cross-response
`H=J_n M^-1 B^T`, post-normal margin `p`, radii
`r_i=mu_i lambda_n_i`, solve the convex program

`min_x f(x)=g^T x + 0.5 x^T W x`

subject to

`||x_i||<=r_i` for every contact, and `p+Hx>=0`.

Zero is feasible and has objective zero, so a certified global minimizer is
passive. The full impact remains passive because the normal stage is passive.
Use deterministic SLSQP with analytic objective/constraint Jacobians. Fail closed
unless solver success, cone/normal feasibility, direct/analytic energy identity,
and convex KKT stationarity, multiplier nonnegativity, and complementarity pass.
Recover active multipliers with nonnegative least squares only for certification;
it does not choose the primal solution.

Preregister zero-friction/zero-slip and classical single-contact reductions;
500 coupled graphs through eight contacts; feasibility, passivity, and KKT gates;
objective never worse than the feasible Round 267 ray and strict improvement on
an observed population; independent random feasible perturbations cannot improve
the certified solution; cone/free/normal active regimes; contact/body/world
equivariance; internal wrench cancellation; replay, mode-budget refusal,
validation/accounting, and nongranting authority.

This round does not claim joint reoptimization of normal and tangent impulses,
persistent stick/slip memory, nonsmooth time stepping, scalable large friction
graphs, collision discovery, hardware safety, or execution authority.
