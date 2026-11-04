# Round 347: coupled spatial contact mobility

## Result

Accepted: **PASS, 10/10 preregistered gates**. Canonical evidence is
`data/round-347-coupled-spatial-contact-mobility.json`.

## Coupled impact result

ABI v17 derives a dense contact-space mobility operator
`W = J M^-1 J^T` from declared body poses, masses, SPD body inertias, velocities,
contact points, and contact frames. With contact impulse coordinates
`lambda_i = (jt1, jt2, jn)`, it solves the convex product-cone program

`min 0.5 lambda^T W lambda + d^T lambda`

subject to `jn >= 0` and `||jt|| <= mu jn`. The normal component of `d` includes
the declared restitution expansion, while tangential components implement coupled
maximum dissipation. Exact Euclidean projection onto each Coulomb cone and
deterministic projected gradient produce the impulse and a global projected-
gradient KKT certificate.

The two-contact chain has off-diagonal mobility magnitude `1.0`, proving that one
contact changes another contact's velocity. The mobility symmetry error is `0`.
Native impulses agree with an independent SLSQP cone optimizer within
`1.2866e-8`; the one-contact two-unit-mass impulse differs from its closed form by
`4.6045e-10`. The projected-gradient norm is `9.9179e-10`, total linear-momentum
residual is `0`, and kinetic-energy change is `-0.596960 J`.

Contact permutation and a global 90-degree rigid-frame rotation preserve local
impulses and energy. An exactly redundant contact pair returns a structured
degeneracy abstention without publishing contact/body results; a one-iteration
budget returns an iteration-limit abstention. Converged v17 results seed determinate
v16 impact modes, but always with `stable_support=false`. Degenerate results fail
that adapter without writing.

The first sealed run used velocities with the wrong sign for the declared
body-B-to-body-A normal, so contacts were separating and three gates correctly
failed. Reversing the fixtures created the intended closing impacts; no native
solver or threshold changed. A later analytic gate incorrectly required exact
floating-point equality and was corrected to the declared numerical tolerance
after measuring `4.6045e-10` error.

ABI-v17 body/contact/policy/contact-result/body-result/summary sizes are
`288 / 160 / 40 / 136 / 112 / 4,696` bytes. Sampled median/p99 is
`454.9 / 855.193 us`; this is not WCET.

## Claim boundary

This establishes instantaneous coupled rigid-contact impact for declared SPD
parameters and positive-definite contact mobility. Singular/redundant cases abstain
rather than select a nonunique impulse. It does not establish compliant deformation,
finite-duration contact force, persistent force dynamics, sensor/terrain truth,
tracking, WCET, hardware safety, deployment, or authority. It remains proposal-only
and runtime/hardware/execution false.
