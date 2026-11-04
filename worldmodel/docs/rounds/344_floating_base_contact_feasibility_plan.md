# Round 344 preregistration: floating-base contact feasibility

Round 343 closes declared fixed-base actuator/source feasibility, but mobile,
legged, aerial-contact, and manipulation systems require floating-base wrench and
support reasoning. Add a fixed-capacity floating-base inverse-dynamics/contact-
wrench feasibility certificate without asserting contact truth.

Declare a 6-DoF base spatial inertia/state, gravity, articulated body tree, stable
contact identities, contact points/frames, unilateral normals, friction
coefficients, torsional/center-of-pressure bounds, and actuator joint efforts.
For a requested generalized acceleration, compute the net base/contact wrench
required by rigid-body dynamics and determine whether bounded contact wrenches can
satisfy force/moment balance, unilateral contact, Coulomb friction, and support
bounds. Use a deterministic fixed-capacity convex solver with explicit residual,
iteration, and abstention certificates.

The sealed harness must test:

1. free-fall, single-support static equilibrium, symmetric double support, and
   externally loaded analytic wrench cases;
2. feasible/infeasible unilateral force, friction, torsion, center-of-pressure,
   and net force/moment balance boundaries;
3. independent high-accuracy convex-reference parity for multi-contact fixtures;
4. frame covariance, contact/body permutation, deterministic ties, and stable
   contact/base/joint identities;
5. power consistency and zero-work ideal static contacts where applicable;
6. solver residual/iteration bounds, warm/cold determinism, degeneracy handling,
   and fail-closed nonconvergence;
7. invalid inertia/contact frames/normals/friction/support bounds, duplicate or
   missing identities, nonfinite values, unit mismatch, capacity, overflow, and
   aliasing fail without partial output;
8. fixed-capacity/allocation-free C ABI integration while ABIs v1-v13 and the
   relocatable SDK remain intact;
9. warning-clean deterministic builds and empirical timing distributions;
10. proposal-only, runtime-inactive, hardware-false, execution-false authority.

Passing may establish contact-wrench feasibility for declared contacts and rigid-
body parameters. It cannot establish contact occurrence or persistence, compliant
contact, terrain truth, impact stability, controller tracking, perception,
middleware, WCET, hardware safety, deployment, or authority.
