# Round 242 Plan: Full Articulated-Inertia Operator

Replace diagonal generalized inertia with a symmetric interval matrix
`H=H0+DeltaH`. First certify the entire box SPD by Weyl's inequality. Let
`B=H0^-1`, `Q=|B| R_H`; require `||Q||_infinity<1`. The absolute Neumann series
gives the entrywise inverse-family bound

`|H^-1-B| <= (I-Q)^-1 Q |B|`.

Symmetrize the numerical radius conservatively, then propagate intervals through

`A_ij = sum_kl J_ik (H^-1)_kl J_jl + C delta_ij`.

Attach the inertia SPD margin, inverse contraction, inverse interval, source
Jacobian/inertia/compliance intervals, and dependency model as provenance. Compose
the resulting symmetric operator box with Round 240 reachability. Well-formed
inertia boxes that fail SPD or inverse contraction abstain without an operator;
malformed/asymmetric boxes raise.

Require point equality; at least 20,000 exhaustive one-contact physical corners;
more than 20,000 sampled full-inertia mechanisms; inverse and operator containment;
sampled SPD and mode consistency; diagonal reduction containing Round 241 bounds;
contact reflection/permutation and generalized-coordinate permutation; widening;
SPD/contraction no-state refusal; deterministic provenance; and nongranting output.

This certifies full elementwise SPD inertia boxes but discards physical parameter
correlations, does not derive `H` or `J` from robot pose/configuration, cross modes,
establish real-time operation, or authorize hardware.
