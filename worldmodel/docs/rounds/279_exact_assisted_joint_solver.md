# Round 279: exact-assisted joint contact solver

## Result

**PASS — 10/10 sealed gates.**

The production joint solver now uses Round 278's complete algebraic one-contact
regime witnesses as deterministic nonlinear starts. A witness is not itself an
accepted transition: every returned body state still passes the existing joint,
gap, cone, dissipation, energy, and energy-identity certificates.

## Evidence

- The historical Round 277 abstention is repaired with joint residual
  `1.99e-15`.
- The frozen Round 278 population moves from `496/500` to `500/500` certified;
  all four known numerical-search abstentions are repaired.
- A fresh `1,000/1,000` one-contact population certifies with no abstentions.
- Maximum joint residual / penetration / cone violation:
  `2.89e-15 / 6.42e-17 / 3.20e-14`.
- Maximum positive combined energy and negative dissipation are both zero;
  maximum energy-identity residual is `2.36e-14`.
- Assisted and unassisted outputs are bitwise identical on 150 multicontact
  comparisons, because exact assistance is scoped to one contact.

## Scientific meaning

The solver failure isolated in Round 277 was not only diagnosed but repaired by
using analytic structure to guide numerical computation. This is the intended
relationship between the mathematical world model and its implementation:
reason about regimes first, then retain numerical certificates as the final
acceptance boundary.

## Boundary

This does not prove universal floating-point termination or multicontact regime
completeness. It does not address changing contact geometry, sensor estimation,
learned residual dynamics, real-time deadlines, or hardware validation.
