# Round 648 Plan — Coupled Self/Environment Multicontact Dynamics

Status: frozen before Gate 1 execution  
Date: 2026-08-20  
Entry completion: 94.40%

## Purpose

Move beyond Round 647's single nonlocal vertex–face contact. One connected
deformable body will approach both a topology-admissible self-contact and a moving
environmental plane. The round must order contact creation, construct a stacked
two-contact operator, solve coupled normal/friction responses without sequential
overwrite, and propagate contact creation/loss through an implicit transition.

## Gates

1. Dimensioned two-contact scenario and shared-body topology contract.
2. Earliest-event certificates, deterministic ordering, and simultaneous-event tie policy.
3. Stacked two-sided contact frames/Jacobians, rank, covariance, and virtual power.
4. Coupled Delassus operator and off-diagonal contact interaction certificate.
5. Monolithic equality, two-normal, and two-Coulomb active-set solve.
6. Event-driven implicit elastic multicontact transition.
7. Contact creation, persistence, release, and no-Zeno substep audit.
8. Geometry/friction/timing uncertainty plus active-set/refinement convergence.
9. Unified zero-code nonvisual multicontact provider.
10. Packaging, complete regression, predecessor preservation, and round seal.

## Scientific invariants

- SI geometry, topology, plane motion, contact thickness, and time are explicit.
- The self-contact pair is nonincident and outside the declared topology radius.
- The environmental contact belongs to the same deformable body but a distinct
  constraint manifold.
- Earliest events are bracketed; strict order and declared tie handling are deterministic.
- Stacked Jacobians use both sides of self-contact and the moving-plane velocity.
- Off-diagonal Delassus blocks are retained and shown to alter at least one response.
- Equality, both unilateral normals, and both Coulomb disks are solved together.
- Contact creation/loss cannot silently overwrite impulses or create a Zeno loop.
- Momentum accounting, complementarity, nonpositive friction work, energy bounds,
  positive element orientation, and convergence remain within frozen tolerances.
- Nonconvergence, inversion, ambiguous undeclared ties, invalid topology, and
  authority escalation fail closed.

## Evidence boundary

This round supplies analytical repository-fixture evidence only. It does not learn
contact geometry or friction, establish general multicontact completeness, prove
large-mesh or real-time scaling, validate a simulator or robot, approve safety,
dispatch hardware, or authorize deployment. It earns no product-completion
percentage by itself.
