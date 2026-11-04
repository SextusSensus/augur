# Round 111 Plan: Decision-Relevant Physical Pair Learning

Date preregistered: 2026-08-09  
Status: weighting equation and alpha grid frozen; no fit or external audit evaluated

Reuse the exact Round 110 prephysics rows, contact-time features, whole-system
full/no-state/no-mechanism paths, ridge `100`, absolute consistency weight `0.1`,
folds, physical outputs, analytic goals, and authority gates.

For every source sibling pair, compute its true analytic cost difference under
each of the four frozen goals. Normalize each difference by that sibling group's
source cost range floor and define relevance as the maximum absolute normalized
difference across goals, clipped to `[0,1]`. Multiply that pair's five-output
physical least-squares contribution by

`w_ij = 1 + alpha * relevance_ij`.

Cross alpha `{0.5,1,2,4}`. The absolute consistency rows remain unweighted.
Whole-system ablations use identical pair weights, folds, and penalties. Goals,
costs, relevance, and oracle outcomes are forbidden at inference; the checkpoint
continues to map state, mechanism latent, and action program to displacement,
velocity, and impulse only.

Candidate feasibility requires unweighted source physical error at most `0.50`
and whole-system state/mechanism degradation at least `10%`. Select feasible
candidates by worst source-friction regret, aggregate source regret, physical
error, then alpha. Open interpolation once after freezing. Passing remains
limited to the zero-velocity prephysics controlled-state planar slice.
