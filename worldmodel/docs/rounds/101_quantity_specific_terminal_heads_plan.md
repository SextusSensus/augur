# Round 101 Plan: Quantity-Specific Terminal Heads

Date preregistered: 2026-08-09  
Status: masks and grids fixed; no Round 101 fit or external audit evaluated

## Architecture

Reuse the exact Round 99 same-depth matched branches. Fit a state-conditioned
no-mechanism model for all five quantities and a separately block-regularized
state-plus-mechanism model. Compose predictions by one of four physically
interpretable mechanism masks:

- impulse only;
- displacement plus impulse;
- velocity plus impulse;
- all outputs.

The base ridge is selected from `10,100`; the mechanism-block ridge from
`100,1000,10000`. This gives 24 full candidates. The checkpoint stores both
component models and the exact five-bit mask.

## Feasibility and gates

For every candidate, construct a paired no-state composition using identically
penalized no-state component models, and construct a no-mechanism composition
from the state-conditioned base model. A candidate is source-feasible only when
physical error is at most 0.50 and both paired ablations are at least 10% worse.
Among feasible candidates minimize worst whole-friction error, aggregate error,
mask name, base ridge, and mechanism ridge. An empty feasible set rejects.

Retain exact same-depth population, sibling/anchor identity, physical error,
analytic ranking, oracle isolation, strict refusal, immutable lineage, and
independent reproduction criteria. External branches are opened only after mask
and penalties freeze.

Passing authorizes quantity-specific four-step terminal physical prediction and
offline analytic ranking on the matched simulator distribution only. It does
not authorize closed-loop control, hardware, or deployment.
