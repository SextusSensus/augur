# Round 263: Simultaneous Frictionless Impact Graph

Result: **FAIL**, 9/10 gates.

The exact active-set LCP assembles spatial normal Jacobians and solves 500 graphs
through eight contacts. Single and block-independent reductions, complementarity,
active restitution, post-impact nonpenetration, total internal linear/angular
wrench cancellation, 100 independent convex-QP objectives, contact/body/world
equivariance, redundant contacts, replay, mode accounting, budget refusal, and
nongranting behavior pass.

The total kinetic passivity gate fails severely. Maximum positive energy change
is `118906.32`. This is not solver residual: complementarity residual is zero and
the QP objective agrees within `2.91e-13`. Independent per-contact Newton
restitution targets are energetically inconsistent when impacts are coupled, so
the resulting contact equations can inject energy while satisfying every local
restitution/complementarity condition.

Round 263 remains negative. The next impact law must impose a global energetic
condition—such as compression/expansion staging or an energy-constrained
restitution map—rather than assigning independent Newton targets. Frictional
simultaneous impact, collision events, hardware, and execution authority remain
unsupported.
