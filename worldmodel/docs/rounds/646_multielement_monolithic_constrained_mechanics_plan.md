# Round 646 Plan — Multi-Element Monolithic Constrained Mechanics

Status: frozen before Gate 1 execution  
Date: 2026-08-19  
Entry completion: 94.40%

## Purpose

Close the analytical gap between Round 645's single tetrahedron, point contact,
and equality-only projection by constructing a conforming deformable mesh and then
composing equality and unilateral constraints in one mechanics path.

## Gates

1. Dimensioned conforming tetrahedral mesh and material-region contract.
2. Global lumped/consistent mass, internal-force, and tangent assembly.
3. Shared-interface continuity and affine patch-test evidence.
4. Global equilibrium, rigid modes, and deterministic sparse operator.
5. Monolithic implicit equality and unilateral-contact solve.
6. Boundary-face contact and friction quadrature.
7. Self-contact candidates with adjacency/topology exclusion.
8. Uncertainty, conservation, and refinement/convergence certificates.
9. Unified nonvisual mesh-transition provider and zero-code journey.
10. Packaging, complete regression, predecessor preservation, and round seal.

## Scientific invariants

- SI dimensions, reference/current geometry, topology, and material regions are explicit.
- Every tetrahedron has positive reference orientation and every face is manifold.
- Shared faces have exactly two incident elements and coherent induced orientation.
- Element masses assemble exactly once into nonnegative global nodal mass.
- Global forces/tangents preserve local constitutive lineage and conservation.
- Equality and inequality constraints cannot silently overwrite one another.
- Nonconvergence, inversion, invalid topology, and ambiguous contact fail closed.

## Evidence boundary

This round supplies analytical repository-fixture evidence only. It does not calibrate
materials or contact, train a model, prove scalable real-time performance, validate a
simulator or robot, approve safety, dispatch hardware, or authorize deployment. It
therefore earns no product-completion percentage by itself.
