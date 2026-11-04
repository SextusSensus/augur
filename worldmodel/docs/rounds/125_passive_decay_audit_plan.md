# Round 125 Plan: Passive-Decay Audit

Date preregistered: 2026-08-09  
Status: **frozen before idle prediction reconstruction**

## Question

Does the calibrated inertial model miss passive frictional velocity decay during
idle programs, causing unnecessary active corrections for zero-displacement
goals under held-out velocity and friction?

## Protocol

Use the 384 already-realized Round 121 `idle` episodes for the zero-displacement
goal. Reconstruct the initial structured state and mechanism latent. Predict the
idle program using the old four-action local model and the calibrated closed
ten-action model. Compare predicted displacement, terminal velocity, impulse,
and external objective cost with the realized ten-action idle trajectory.

Report errors by partition, friction, and initial velocity. Also report how often
each predictor selected `idle_constant` in the matched Round 124 ranking record.
No fitting, execution, selection, or threshold change is permitted.

If the calibrated model systematically overpredicts residual motion or idle
cost on held-out-velocity populations, the next model intervention should add a
dimensioned passive-decay baseline and learn only residual contact/action
effects. Otherwise, retain the predictor-policy interaction as unresolved.
