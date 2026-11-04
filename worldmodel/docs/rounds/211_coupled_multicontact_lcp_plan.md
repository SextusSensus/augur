# Round 211 Plan: Coupled Multi-Contact Complementarity

## Mechanics

For a four-body one-dimensional chain, candidate adjacent contacts define
`J v` as relative closing velocities and
`A = J M^-1 J^T`. Learned restitution demand is `b_i=(1+e_i)c_i`. Joint
impulses solve the linear complementarity problem

`j >= 0`, `w = A j - b >= 0`, `j^T w = 0`.

State update is `v' = v - M^-1 J^T j`. Because neighboring rows share a body,
off-diagonal entries of `A` are nonzero. Independent pairwise impulses discard
that coupling and are the primary ablation.

## Benchmark and gates

Fit demand factors only on source masses/restitution values. Open disjoint
held-out mechanisms once. The coupled model must beat independent-pair and
persistence velocity RMSE; conserve momentum; satisfy primal, dual, and
complementarity residuals at `1e-10`; create no kinetic energy; preserve chain
reflection; exercise zero through three candidate contacts and multiple active
sets; and expose pairwise complementarity failure. No runtime authority follows.

## Boundary

This analytical rigid one-dimensional instantaneous-impact benchmark omits
friction, geometry beyond a chain, sustained force, deformation, gravity,
sensing, control, simulation transfer, and hardware.
