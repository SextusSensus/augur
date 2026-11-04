# Round 123 Plan: Matched Commitment Audit

Date preregistered: 2026-08-09  
Status: **frozen before matched execution**

## Question

Does replanning itself explain Round 121's failure against the old fixed policy,
or does that advantage depend on the old fixed policy's different predictor?

## Intervention

Freeze every Round 121 context, goal, action library, objective, latent
identification procedure, safety envelope, simulator, and the accepted Round 120
checkpoint. For every recorded calibrated episode, initialize the identical
state, rank once with the same calibrated full-horizon model, and execute all
ten actions of that selected program without replanning. The initial selected
program must exactly match the first program selected by the paired Round 121
replanning episode.

No model fitting, prefix selection, policy selection, threshold change, or
external-to-source feedback is permitted. Report paired cost differences and
win rates by partition, friction, and goal. This is a causal controller-structure
audit, not a new authority claim.

## Interpretation

- If matched commitment beats replanning specifically on the failed friction
  populations, prioritize commitment/hysteresis control.
- If matched commitment does not reproduce the old fixed advantage, attribute
  that advantage to the old predictor-policy combination and next compare
  model-specific initial rankings and realized program outcomes.
- If neither explanation is sufficient, retain the failure as unresolved and
  preregister a finer matched intervention.
