# Round 347 preregistration: coupled spatial contact mobility

Round 346 proves hybrid modes and persistence for independent isotropic contact-
space blocks. General simultaneous rigid-body contact has off-diagonal mobility:
an impulse at one contact changes velocity at others. Add a fixed-capacity coupled
spatial contact operator derived from body masses, SPD inertias, poses, contact
points, normals, and tangent frames, then solve unilateral restitution and product-
cone maximum-dissipation friction without assuming block independence.

The solver must expose the full `3m x 3m` symmetric mobility matrix, normal and
tangential KKT certificates, solver convergence/abstention, momentum and energy
closure, and mode-consistent post-impact velocities. Singular or ill-conditioned
operators must use a declared tolerance and abstain when a unique certified result
cannot be established. ABI v16 may promote impact/persistence only from a valid
coupled result when off-diagonal mobility is present.

The sealed harness must test:

1. closed-form one-contact agreement with ABI v16 and analytic two-body impacts;
2. coupled two/three-contact chains, simultaneous symmetric impacts, redundant
   contacts, and near-singular geometries;
3. independent high-accuracy convex/QP or complementarity reference parity;
4. unilateral, restitution, product Coulomb cone, maximum-dissipation KKT,
   impulse-momentum, angular-momentum, and passivity identities;
5. contact/body permutation, rigid-frame covariance, stable IDs, and deterministic
   ties;
6. solver iteration/residual bounds and fail-closed degeneracy/nonconvergence;
7. invalid mass/inertia/pose/Jacobian/frame/friction/restitution/units/topology,
   nonfinite, capacity, overflow, and alias failures without partial output;
8. fixed-capacity/allocation-free ABI v17, ABI-v16 mode integration, ABI-v15 support
   selection, and ABIs v1-v16 relocatable SDK integrity;
9. warning-clean deterministic builds and empirical timing distributions; and
10. proposal-only, runtime-inactive, hardware-false, execution-false authority.

Passing may establish coupled instantaneous rigid-contact impact for declared
rigid parameters. It cannot establish compliant deformation, persistent force
dynamics, sensor/terrain truth, controller tracking, WCET, hardware safety,
deployment, or authority.
