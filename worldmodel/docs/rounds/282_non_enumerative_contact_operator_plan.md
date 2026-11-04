# Round 282 preregistration: non-enumerative contact operator

## Question

Can coupled normal complementarity and elastoplastic radial return be solved in
one continuous residual system without enumerating `2^n` normal active masks?

## Equations

For normal impulse `lambda`, normal endpoint residual `w`, elastic tangent state
`e`, and radial-return trial `r`:

`Phi(lambda, w) = sqrt(lambda^2 + w^2) - lambda - w = 0`

`e - projection_ball(r, mu lambda / (dt k)) = 0`.

The first is the Fischer-Burmeister complementarity function. The second is the
same constitutive projection accepted in earlier rounds. A bounded nonlinear
least-squares solve handles all contacts simultaneously; its unknown dimension
is `3n` and it does not loop over active masks.

## Frozen scope

This round operates on a symmetric positive-definite contact Delassus operator,
not full bodies. Independently constructed feasible problems contain inactive,
stick, and slip contacts at sizes 8, 16, 32, and 64. Acceptance requires direct
post-solve complementarity and radial certificates; optimizer success alone is
insufficient.

## Falsifiers

- Mixed regimes cannot be recovered reliably at the declared sizes.
- Residual, nonnegativity, complementarity, or radial-return bounds fail.
- Contact permutation changes the physical solution beyond tolerance.
- Empirical work shows active-mask enumeration or exponential candidate count.
- Failure returns a fabricated solution or grants execution authority.

Passing demonstrates a promising polynomial-dimension operator method, not a
proof of polynomial iteration complexity, unique solutions, rigid-body
integration, real-time performance, or hardware validity.
