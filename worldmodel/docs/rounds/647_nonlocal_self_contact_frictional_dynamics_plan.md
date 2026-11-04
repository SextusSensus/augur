# Round 647 Plan — Nonlocal Self-Contact and Frictional Dynamics

Status: frozen before Gate 1 execution  
Date: 2026-08-19  
Entry completion: 94.40%

## Purpose

Close two explicit Round 646 limitations: its minimal two-tetrahedron topology had no
admissible nonlocal self-contact pair, and its surface-friction traction was audited
separately rather than coupled into the solved transition. This round constructs a
connected multi-element fold with topology-distant surface features, detects swept
contact, and couples normal and tangential impulses into one implicit mechanics step.

## Gates

1. Dimensioned connected tetrahedral-chain and nonlocal surface-pair contract.
2. Robust vertex–triangle closest-point witnesses and admissible nonlocal candidates.
3. Swept vertex–face continuous collision detection and conservative time of impact.
4. Contact normal/tangent frames, relative-velocity Jacobians, and covariance.
5. Monolithic equality, unilateral-normal, and Coulomb-friction impulse solve.
6. Coupled implicit deformable transition with internal, constraint, and contact terms.
7. Complementarity, maximum dissipation, momentum, energy, and solver convergence.
8. Geometry/friction/time-step uncertainty plus refinement and event-time certificates.
9. Unified nonvisual self-contact transition provider and zero-code journey.
10. Packaging, complete regression, predecessor preservation, and round seal.

## Scientific invariants

- SI dimensions, reference/current geometry, topology, and time are explicit.
- Every tetrahedron remains positively oriented and the connected face complex is
  manifold with coherent shared-face orientation.
- A self-contact pair is admissible only when its features are neither incident nor
  within the declared topological exclusion radius.
- Closest-point barycentric coordinates reconstruct the witness and lie on the closed
  triangle; distance and classification are deterministic at feature boundaries.
- Continuous collision detection brackets the earliest admissible contact and never
  reports a later event as the first event.
- Contact Jacobians compute relative velocity from both vertex and face-node motion.
- Normal complementarity and Coulomb maximum dissipation are solved together with
  equality constraints; no stage may silently overwrite another stage's impulse.
- Friction performs nonpositive work and the complete discrete step preserves the
  declared momentum/energy inequalities within frozen tolerances.
- Nonconvergence, inversion, invalid topology, ambiguous event order, and authority
  escalation fail closed.

## Evidence boundary

This round supplies analytical repository-fixture evidence only. It does not identify
contact geometry or material/friction parameters from sensors, train learned weights,
prove large-mesh or real-time performance, validate a simulator or robot, approve
safety, dispatch hardware, or authorize deployment. It earns no product-completion
percentage by itself.
