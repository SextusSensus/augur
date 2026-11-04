# Round 649 Plan — Multi-Body Contact-Graph Reasoning

Status: frozen before Gate 1 execution  
Date: 2026-08-20  
Entry completion: 94.40%

## Purpose

Move from Round 648's two contacts on one deformable body to a scene containing
independently moving bodies. The first reference scene contains one deformable
tetrahedral body, one inertial rigid sphere, and one moving environmental plane.
The reasoning core must preserve body identity and body-local state while predicting
contact events and coupled consequences across a typed contact graph.

## Gates

1. Dimensioned multi-body scene, inertial state, and typed contact-graph contract.
2. Broad-phase candidates and narrow-phase signed-distance witnesses.
3. Earliest inter-body/environment event ordering and simultaneous-event policy.
4. Body-local/contact-frame Jacobians and virtual-power covariance.
5. Coupled deformable/rigid/environment Delassus operator.
6. Monolithic normal/Coulomb response with rigid angular impulse.
7. Event-driven implicit multi-body state transition.
8. Persistent body/contact identity, lifecycle, and no-Zeno audit.
9. Uncertainty/refinement audit and unified zero-code nonvisual provider.
10. Packaging, complete regression, predecessor preservation, and round seal.

## Scientific invariants

- Every state, geometry, inertia, time, and contact quantity has explicit SI units.
- Body identity is stable and separate from contact identity.
- Rigid mass and body-frame inertia are finite and positive definite.
- Deformable element orientation remains positive at declared endpoints.
- The contact graph is typed, connected, free of self-edges, and exactly consistent
  with the declared body/contact endpoints.
- Inter-body and environment signed gaps cross zero inside the declared horizon.
- Later gates must retain off-diagonal coupling and rigid angular response.
- Invalid lineage, dimensions, inertia, topology, identities, nonfinite values, or
  authority escalation fail closed.

## Evidence boundary

This round remains analytical repository-fixture evidence. It does not establish
broad collision completeness, learned scene understanding, calibrated real-world
parameters, real-time scaling, simulator or hardware validity, safety approval,
deployment approval, or physical execution authority. It earns no product percentage
without evidence that closes a weighted product requirement.
