# Round 348 preregistration: compliant persistent contact dynamics

Round 347 closes instantaneous coupled rigid impact but cannot represent finite-
duration force, deformation, damping, or stored contact energy. Add a fixed-
capacity compliant contact state and implicit time-step certificate that evolves
normal deformation, tangential elastic displacement, stick/slip plastic history,
and dissipated energy under declared stiffness, damping, friction, and timestep.

Use a passive unilateral normal law and an elastoplastic tangential law with an
explicit stored-energy function. The implicit solve must couple through the full
body-derived spatial mobility, enforce nonpenetration/force bounds and Coulomb yield,
and expose convergence, force/momentum balance, energy inequality, and state-commit
certificates. ABI v16 persistence may promote support only from converged states;
ABI v15 must consume derived finite contact wrenches rather than assumed ones.

The sealed harness must test:

1. analytic Kelvin-Voigt/Hunt-Crossley-style one-contact limits, loading/unloading,
   equilibrium, and zero deformation;
2. stick, slip, reversal, hysteresis, plastic accumulation, stored/released energy,
   and nonnegative dissipation;
3. coupled multi-contact stacks/chains against an independent high-accuracy implicit
   integrator or convex incremental-potential reference;
4. timestep subdivision, zero-duration identity, stiff-limit convergence toward
   ABI-v17 rigid impulse, and long-time equilibrium;
5. frame covariance, contact/body permutation, stable identities, and deterministic
   ties;
6. solver residual/iteration/conditioning bounds and fail-closed nonconvergence;
7. invalid stiffness/damping/friction/inertia/frame/units/time/topology, nonfinite,
   capacity, overflow, stale state, and alias failures without partial output;
8. fixed-capacity/allocation-free ABI v18, ABI-v17 impact initialization, ABI-v16
   persistence, ABI-v15 wrench integration, and ABIs v1-v17 SDK integrity;
9. warning-clean deterministic builds and empirical timing distributions; and
10. proposal-only, runtime-inactive, hardware-false, execution-false authority.

Passing may establish finite-step compliant contact dynamics under declared lumped
laws. It cannot establish material parameter truth, continuum deformation, sensor/
terrain truth, controller tracking, WCET, hardware safety, deployment, or authority.
