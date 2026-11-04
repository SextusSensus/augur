# Round 250 Plan: Coupled-Contact Contraction Certificate

Round 249 gives strong finite evidence but no operator-specific theorem. This
round preregisters a conservative sufficient certificate before implementation.

For contact `i`, write its supported local block as
`A_ii=diag(a_ni,H_ti)`, with `m_i=lambda_min(H_ti)`,
`M_i=lambda_max(H_ti)`, and friction `mu_i`. The normal-first local response is

`lambda_n=max(0,e_n/a_n)`,

followed by the `H_t`-metric projection of `H_t^-1 e_t` onto the Euclidean ball
of radius `mu lambda_n`. Metric projection is nonexpansive in its point argument;
changing the ball radius contributes at most `sqrt(M/m)|Delta r|` in Euclidean
norm. Therefore a conservative block Euclidean Lipschitz constant is

`L_i = || [[1/a_n, 0], [mu sqrt(M/m)/a_n, 1/m]] ||_2`,

where the two scalar input magnitudes are `|Delta e_n|` and
`||Delta e_t||_2`.

For the simultaneous best-response map, define the nonnegative comparison gains

`G_ij=L_i ||A_ij||_2` for `i != j`, and `G_ii=0`.

If `q=max_i sum_j G_ij < 1`, the map is a contraction in the maximum block
Euclidean norm. Banach's theorem gives a unique fixed point and global Jacobi
convergence; standard sequential evaluation of a contraction gives convergence
of the contact-wise Gauss-Seidel iteration to that same fixed point.

Preregister gates for exact block-diagonal acceptance (`q=0`), scalar/contact
scaling invariance, conservative finite-difference local-response domination,
accepted-population convergence from multiple starts, agreement between
Gauss-Seidel and independent Jacobi, rejection of deliberately noncontractive
comparison matrices, malformed/operator refusal, deterministic replay, exact
certificate provenance, and nongranting authority. Certification failure must
expose no fixed point and must not claim divergence. Runtime, hardware, and
execution authority remain false.
