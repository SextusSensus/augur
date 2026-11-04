# Round 589 polyhedral force-closure grasp certificate: plan

Status: preregistered

## Objective

Replace proximity-only grasp reasoning with the first rigorous 3D grasp-stability
primitive. Construct dimensionless spatial wrench generators from observed contact
points, oriented contact frames, Coulomb friction, object COM, and characteristic
length. Certify positive-span force closure and bounded external-wrench resistance
under per-contact normal-force caps.

## Mathematical gates

- Closure requires rank six and a strictly positive max-min convex-combination margin.
- External scenarios minimize maximum contact-cap utilization subject to exact wrench balance.
- Translation, rigid rotation with contact frames, uniform geometry/length scaling,
  and contact permutation preserve the certificate within tolerance.
- A tetrahedral frictional grasp closes; frictionless, rank-deficient, insufficient-
  force, and high-disturbance counterexamples do not.
- Malformed frames, dimensions, nonfinite values, negative friction, invalid caps,
  cone resolution, or length fail closed.

## Claim boundary

The Coulomb cone is an inscribed finite polyhedron, not the exact circular cone. This
round proves a static wrench certificate only; it does not yet authorize attachment,
control execution, collision-free motion, hardware grasping, or dynamic stability.
