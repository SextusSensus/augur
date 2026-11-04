# Round 62 Decision-Diversity Substrate Plan

Date preregistered: 2026-08-09  
Status: **preregistered before oracle-diversity inspection**

## Question

Do six explicit dimensioned cost regimes applied to the matched Round 50
interventions produce enough simulator-optimal action diversity to evaluate
goal-conditioned choice rather than one dominant action?

## Frozen regimes

All regimes maximize positive-x progress with the Round 61 equation and scales
`J_scale=0.20 N*s`, `action_scale=1.50 m/s`. They differ only in declared
progress scale and cost weights:

| Regime | Progress scale | Contact | Impulse | Action |
|---|---:|---:|---:|---:|
| progress_first | `0.02 m` | 0.10 | 0.10 | 0.05 |
| contact_averse | `0.02 m` | 2.00 | 0.50 | 0.05 |
| impulse_averse | `0.02 m` | 0.25 | 2.00 | 0.05 |
| effort_averse | `0.02 m` | 0.10 | 0.10 | 0.75 |
| gentle_progress | `0.02 m` | 0.50 | 0.75 | 0.25 |
| hold_position | `1.00 m` | 1.00 | 1.00 | 0.50 |

Every regime is a user-visible preference contract, not a learned reward.

## Oracle-only construction

Use the same five calibration and three unseen paired transition-zero groups.
Compute utilities only from matched simulator outcomes and action vectors. This
round does not evaluate or select with model predictions; it validates whether
the proposed benchmark is decision-identifying.

## Frozen gates

1. exact Round 50/56/61 lineage, matched groups, action vectors, outcome units,
   and objective authority identities;
2. exact six named regimes, equation, scales, weights, higher-is-better
   direction, and lexicographic tie rule;
3. exactly 48 group-regime decisions and five candidates per decision, with no
   model-prediction reads;
4. at least three distinct oracle-optimal actions across all decisions;
5. at least three distinct oracle-optimal actions in calibration decisions and
   at least three in unseen-friction decisions;
6. no action occupies more than 70% of oracle selections overall or within
   either role;
7. every physical group changes selected action across at least two regimes;
8. at least 75% of decisions have a unique optimum separated from second best
   by >=0.02 dimensionless utility; all utilities are finite;
9. duplicate regime names, wrong units/direction/equation/identity, negative or
   nonfinite weights/scales/outcomes, missing actions, target injection into a
   deployable objective input, and model-prediction use are refused;
10. suite artifact, oracle utilities, selections, margins, diversity metrics,
    refusals, and evidence reproduce byte-identically while upstream stays
    unchanged.

## Claim boundary

Passing accepts a decision-diverse oracle benchmark substrate. It does not grant
model goal-conditioning, action-selection transfer, planning, policy, hardware,
or safety authority.

## Planned artifacts

- `src/decision_regime.py`;
- `configs/round62_decision_diversity_substrate.json`;
- `checkpoints/round-62-objective-suite-v0_1.json`;
- `experiments/62_decision_diversity_substrate_harness.py`;
- `data/round-62-decision-diversity-substrate.json`;
- `docs/rounds/62_decision_diversity_substrate.md`.
