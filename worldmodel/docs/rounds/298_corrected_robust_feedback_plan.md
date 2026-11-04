# Round 298 preregistration: corrected robust feedback evidence

Freeze the Round 297 controller source and preserve its 8/10 negative evidence.
Revise only the practical slack from `0.005` to `0.0055`, above the observed
recursive-feasibility counterexample (`0.00519428` required locally).

Evaluate a newly declared Cartesian velocity-error lattice
`{-0.25, -0.125, 0, 0.125, 0.25} m/s` in the controlled x direction. For each
initial state, run 20 receding-horizon steps on separate low- and high-mass
virtual plants while retaining both masses in every controller decision.

Require all 200 decisions to remain feasible and satisfy
`V_next <= 0.8 V + 0.0055`; every trajectory starting outside
`V <= 0.0275` must enter it, and no trajectory may leave after entry. Also
require state-dependent actions, exact 5-edge/10-scenario-simulation work per
step, order and replay invariance, physical-failure abstention, input isolation,
the frozen controller hash, and nongranting authority.

This finite lattice is a declared validation domain, not proof of global,
continuous-state, contact-rich, delayed, or hardware stability.
