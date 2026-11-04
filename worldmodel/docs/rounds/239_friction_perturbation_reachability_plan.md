# Round 239 Plan: Friction-Perturbation Reachability

Inside one Coulomb mode, uncertain friction changes slip constraint rows of the
mode matrix. Write

`M(mu)=M0+DeltaM`, `B=M0^-1`, `E=B DeltaM`.

For interval friction radii, compute a structured upper bound `rho` on
`||E||_infinity`. If `rho<1`, every matrix in the friction box is invertible and
`||(I+E)^-1||_infinity <= 1/(1-rho)` by the Neumann series.

With center solution `x0=B R d0`, bound simultaneous demand and friction effects:

`||x-x0||_infinity <= (||B R delta_d||_infinity +
 ||B DeltaM x0||_infinity)/(1-rho)`.

Use this radius to enclose impulses and `w=A x-d`, then prove the selected mode's
normal, cone-slack, and slip-sign inequalities over the full `(d,mu)` box. Return
no hull when contraction or mode support fails.

Require nonvacuous one-to-three-contact certification with slip cases; containment
of every explicit `(d,mu)` corner and 20,000 interiors; point agreement; inclusion
of Round 238 fixed-friction hulls; monotone bound growth under uncertainty widening;
reflection and permutation equivariance; high-uncertainty contraction refusal;
mode-boundary and invalid-input refusal; replay; and nongranting outputs.

This is a conservative norm enclosure, not an exact component hull. It fixes `A`
and a single mode and does not cover mode-crossing boxes, operator uncertainty,
persistent feedback, hardware, or execution.
