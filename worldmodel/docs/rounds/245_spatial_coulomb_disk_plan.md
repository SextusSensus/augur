# Round 245 Plan: Spatial Coulomb-Disk Contact

For one 3D point contact in coordinates `(normal,tangent1,tangent2)`, require a
symmetric positive-definite effective operator whose normal/tangent blocks are
orthogonal. Solve normal complementarity first:

`lambda_n=max(0,d_n/A_nn)`.

If separated, return exactly zero. Otherwise minimize tangential contact objective
`0.5 lambda_t^T A_tt lambda_t-d_t^T lambda_t` subject to the circular Coulomb disk
`||lambda_t||2<=mu lambda_n`. The unconstrained minimizer gives stick. For slip,
solve the KKT system `(A_tt+alpha I)lambda_t=d_t` with `alpha>=0` chosen by
bisection so `||lambda_t||2=mu lambda_n`.

Require exact separation, stick stationarity, slip-disk saturation, KKT residual,
zero-friction behavior, passivity, tangent-plane rotation equivariance, reduction
to the supported scalar tangent law, deterministic replay, malformed/coupled-
operator refusal, and nongranting authority.

This is a single instantaneous point contact with block-orthogonal effective
coordinates. General normal/tangent coupling, multiple spatial contacts, rolling/
torsional friction, persistence, hardware, and execution remain unsupported.
