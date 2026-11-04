# Round 302 preregistration: contact-coordinate safety barriers

Freeze Round 301 negative evidence. Extend scenario planning without changing
its selection mathematics to expose terminal tracked-gap predictions in the
same deterministic track/scenario order.

For each live track use the conservative initial coordinate
`g0 = gap_mean - confidence_sigma * sqrt(gap_var)`. An action satisfies the
discrete contact barrier only when every scenario has
`g_next >= max(0, (1-alpha) g0)`.

For `alpha=1`, this is solver-native nonpenetration. Keep linear-position
barriers for explicitly geometric free-space constraints; do not reinterpret
compliant contact coordinates as rigid body-center planes.

Require corrected tolerance-based analytic audits, body-frame normal semantics,
complete track/scenario gap provenance, safe 20-step support feedback, deliberate
negative-gap and forced-physics abstention, order/frame/replay invariance, exact
bounded work, isolation, source hashes, and nongranting authority.

Passing establishes only finite-scenario nonpenetration for tracked solver
contacts. It does not establish unseen-object avoidance, full object shapes,
swept-volume collision safety, delay robustness, hardware safety, or authority.
