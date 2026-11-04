# Round 124 Plan: Predictor-Policy Ranking Audit

Date preregistered: 2026-08-09  
Status: **frozen before ranking reconstruction**

## Question

Why does the old local predictor select better committed programs than the
calibrated full-horizon predictor on held-out friction, while performing much
worse on source and held-out velocity?

## Frozen paired protocol

Use the already-realized Round 121 old-fixed episodes and Round 123 matched
calibrated-commitment episodes. Pair all 1,536 context-goal cases. Reconstruct
the identical initial state and mechanism latent, then reproduce:

1. the old Round 113 predictor's four-action ranking;
2. the Round 120 calibrated predictor's closed ten-action ranking.

Reconstructed selected programs must exactly equal the recorded programs. No
program execution, fitting, threshold change, or policy selection occurs in
this round. Each predictor's selected program has already been executed from
the same simulator state, providing a two-program crossed realized comparison.

Report selection agreement, predicted preference, realized preference,
preference accuracy, selected-program prediction error, and two-program
realized regret by partition, friction, and goal. Report zero-displacement goals
separately because Round 122 localized the largest joint-transfer difference
there.

## Interpretation

- If the old predictor has lower realized regret and higher preference accuracy
  on failed friction partitions, investigate which short-horizon physical cue
  transfers and is lost in full-horizon aggregation.
- If its realized advantage is not supported by better predicted ordering,
  investigate execution-specific action patterns or objective mismatch.
- If zero-goal cases dominate, add an explicit action-value option for preserving
  the current state rather than altering model dynamics or transfer thresholds.

Passing accepts only exact causal localization of the predictor-policy
interaction, not controller, hardware, or deployment authority.
