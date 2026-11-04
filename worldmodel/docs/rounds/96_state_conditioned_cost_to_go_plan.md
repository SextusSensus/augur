# Round 96 Plan: State-Conditioned Cost-to-Go

Date preregistered: 2026-08-09  
Status: representation fixed; no Round 96 model fit or external audit evaluated

## Missing capability

Round 95 showed that the accepted open-loop program score is not a Markov
state-action value. Round 96 learns realized remaining cost from current
robot-object geometry, object velocity, remaining target, execution depth, six
causal mechanism coordinates, and a padded ten-action future program.

## Dataset

Construct rows from all frozen Round 86 trajectories at every one of ten
post-probe decision depths and all four goals. Each label is the dimensioned
terminal cost from the current state to the original absolute target, including
only future impulse. This yields 23,040 fixed-program rows: 14,400 source and
8,640 untouched.

Add exactly 600 source-only on-policy rows by replaying the 120 causal source
episodes recorded by Round 95 and sampling depths `0,2,4,6,8`. Their action
program is the realized remaining action list padded with idle. No external
on-policy row enters training or selection. The 8,640 untouched fixed-program
rows remain sealed until architecture and ridge are frozen.

## Model and ablations

Predict `log(1 + cost-to-go)` with standardized ridge regression. Task/program
features contain remaining goal, progress, exact ordered actions, and action
count/time moments. State features add relative robot-object geometry, object
velocity, their squares, and state/action interactions. Mechanism features add
the six named probe coordinates with action and goal/action interactions.

Compare full, no-current-state, and no-mechanism models under identical
whole-friction folds. Select ridge by worst-fold normalized RMSE, then mean
normalized RMSE and ridge. Train only on source fixed plus source on-policy rows.

## Gates

- exact immutable Round 95/Round 94/Round 86/simulator lineage;
- exact 14,400 source fixed, 600 source on-policy, and 8,640 untouched fixed
  rows, with no external selection reads and exact trajectory continuity;
- source and untouched normalized RMSE at most 0.50;
- removing current state and removing causal mechanism coordinates each worsen
  held-source RMSE by at least 10%;
- depth-zero source and untouched normalized ranking regret at most 0.15, with
  untouched Spearman rho at least 0.40;
- strict schema refusal, finite nonnegative inverse-transformed costs,
  immutable inputs, and independent-process reproducibility.

Passing authorizes state-conditioned cost-to-go prediction and offline ranking
on the frozen simulated trajectory distribution. It does not authorize a
closed-loop policy, action dispatch, hardware, or deployment.
