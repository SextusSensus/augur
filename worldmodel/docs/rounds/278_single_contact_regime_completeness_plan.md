# Round 278 preregistration: single-contact regime completeness

## Question

When the joint implicit contact solver abstains for one contact, is the
classical Coulomb/elastoplastic problem itself inconsistent, or did the
nonlinear numerical search miss a valid solution?

## Frozen scope

This round covers one unilateral point contact, a two-dimensional tangent
plane, backward Euler, linear tangential elasticity, radial return, and a
symmetric positive-definite local Delassus operator. It does not claim
multicontact completeness, regularize the constitutive law, or grant runtime
authority.

## Independent method

Enumerate the three exhaustive classical regimes:

1. inactive contact by direct inequality;
2. active stick by one 3-by-3 linear solve and disk feasibility;
3. active slip by eliminating normal impulse and converting tangent alignment
   to a quartic in `t = tan(theta/2)`, checking every real root plus the point
   at infinity.

The audit is diagnostic only. It may classify an abstention, but it must never
manufacture a body state or weaken the production solver's certificate.

## Falsifiers

- A production-accepted one-contact state is absent from the enumerated
  regimes.
- A purported regime violates complementarity, radial return, or its regime
  inequalities above tolerance.
- The historical Round 277 abstention has an enumerated valid regime.
- Classification changes under a rigid rotation.
- Any classified abstention returns an executable next state or authority.

## Evidence gates

The sealed harness will test analytic inactive/stick/slip fixtures, replay the
Round 277 case, compare against broad random one-contact production solves,
check rotation equivariance, freeze dependencies, and verify fail-closed
authority and serialization.
