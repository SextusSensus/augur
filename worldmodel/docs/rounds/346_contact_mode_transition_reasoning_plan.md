# Round 346 preregistration: contact-mode transition reasoning

ABI v15 requires contacts to be declared stable. A physical-world reasoner must
distinguish separated, approaching, impacting, sustained-stick, sustained-slip,
and separating modes before treating a contact wrench as available. Add a fixed-
capacity nonvisual contact-mode transition certificate driven by declared signed
gap, relative normal/tangential velocity, effective mass, restitution, friction,
and uncertainty intervals.

The model must enforce nonpenetration and impulse-momentum balance, unilateral
normal impulse, maximum-dissipation Coulomb friction, restitution bounds, and
post-impact mode consistency. It must abstain where uncertainty permits mutually
incompatible modes and must never promote a merely possible contact to stable
support. Sustained contacts must bind into ABI v15 only after a valid persistence
certificate; separating/uncertain contacts must remain unavailable.

The sealed harness must test:

1. analytic separated, grazing, elastic/inelastic impact, sticking, sliding, and
   separating cases;
2. impulse-momentum, kinetic-energy/passivity, restitution, complementarity, and
   friction maximum-dissipation identities;
3. independent high-accuracy impact/contact reference parity in multi-contact
   fixtures, including simultaneous and near-degenerate impacts;
4. frame covariance, body/contact permutation, stable identities, and deterministic
   ties;
5. uncertainty intervals crossing gap/velocity/friction mode boundaries with
   explicit abstention and no false stable-contact promotion;
6. persistence hysteresis, dwell time, intermittent loss, zero-duration, and time-
   subdivision invariants;
7. malformed inertia/Jacobian/gap/velocity/friction/restitution/units/time/topology,
   nonfinite, capacity, overflow, and alias failures without partial output;
8. fixed-capacity/allocation-free ABI v16, ABI v15 composition, and ABIs v1-v15
   relocatable SDK integrity;
9. warning-clean deterministic builds and empirical timing distributions; and
10. proposal-only, runtime-inactive, hardware-false, execution-false authority.

Passing may establish contact-mode transitions for declared nonvisual physical
state and uncertainty. It cannot establish sensor truth, compliant deformation,
terrain truth, controller tracking, real-time performance, hardware safety,
deployment, or authority.
