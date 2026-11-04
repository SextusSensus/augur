# Round 213 Plan: Coupled Sustained Contact Stack

For three vertical bodies, gaps include ground-to-body and both inter-body
separations. With gap Jacobian `G`, free velocity `v_f`, mass matrix `M`, and
step `h`, solve

`0 <= lambda perpendicular to g' >= 0`,

`g' = g + h G v_f + h G M^-1 G^T lambda`.

Then `v'=v_f+M^-1 G^T lambda`. Learned free acceleration remains source-only.
At static zero-force support, impulses must transmit weight exactly: ground
supports all masses, the first internal contact supports the two upper masses,
and the second supports the top mass, each multiplied by `g h`.

Evaluate disjoint masses, gravity, forces, and step sizes recursively. Require
lower state RMSE than free and diagonal-independent projection; nonnegative gaps
and impulses; complementarity and momentum residuals at `1e-10`; exact static
force transmission at three step sizes; monotone top-body lift under intervention;
and a strong independent-contact failure. This remains an analytical frictionless
three-body stack without deformation, sensing, simulator transfer, or authority.
