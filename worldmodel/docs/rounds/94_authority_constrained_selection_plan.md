# Round 94 Plan: Authority-Constrained Selection

Date preregistered: 2026-08-09  
Status: Round 93 source traces inspected; Round 94 external outcomes unopened

## Fixed hypothesis

Round 93 selected regularization by regret before checking an independent
causal-authority gate. Round 94 changes only selection order. Architecture,
six physical coordinates, pair population, splits, margins, thresholds, and
all numerical authority criteria remain unchanged.

## Source-only selector

Fit the full dimensioned, observable, and no-goal-interaction models for every
ridge using identical complete-friction folds. First select the observable
reference by its existing worst-regret, mean-regret, pair-RMSE ordering. A full
candidate is eligible only when:

- observable-reference pair RMSE divided by candidate pair RMSE minus one is
  at least 10%;
- same-ridge no-goal pair RMSE divided by candidate pair RMSE minus one is at
  least 2%;
- zero-threshold source retention is at least 25%, agreement at least 45%,
  normalized regret at most 0.15, and every friction fold retains a decision.

Among eligible candidates, minimize worst-fold regret, then mean regret, pair
RMSE, and ridge. If no candidate is eligible, reject without opening external
outcomes. After choosing the ridge, select confidence using the unchanged
source constraints and ordering. Only then fit all source pairs and open the
untouched interpolation role once.

## Acceptance gates

Retain every Round 93 lineage, population, schema, invariance, antisymmetry,
ranking, causal-dependence, refusal, and reproducibility gate. Additionally
require the selector to reproduce its declared candidate feasibility from raw
source traces and make zero external selection reads.

Passing authorizes offline dimensioned causal-mechanism ranking among fixed
simulated candidate programs. It does not authorize recursive planning,
execution, policy learning, hardware probing, safety, or deployment.
