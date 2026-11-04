# Round 44: Shared-Episode State-Contact Integration

Date: 2026-08-09  
Result: **failed (9/10 gates passed)**  
Evidence: `data/round-44-shared-state-contact-integration.json`

## Why this test mattered

Round 39 state forecasting and Round 43 contact occurrence were accepted on
different forecast-command protocols. Round 44 evaluated their frozen outputs
against the same Round 40 episode, action, horizon, state target, and
force-bearing target before permitting a combined contract.

## Interpolation result

| Quantity | Frozen model RMSE/score | Baseline | Improvement |
|---|---:|---:|---:|
| Position | `0.02106 m` | `0.07015 m` persistence | 70.0% |
| Velocity | `0.45702 m/s` | `0.33198 m/s` persistence | **-37.7%** |
| Contact | AUROC `0.9933` | Brier improvement | 88.8% |

Contact ECE remained `0.0378`. Position unexpectedly retained a strong aggregate
advantage, although it does not consume future action and therefore must not yet
be treated as a generally action-conditioned position model.

Velocity failed decisively. The analytic decay formula remained excellent for
idle and retract episodes (`0.04775 m/s` versus `0.46114 m/s` persistence), but
future chase actions introduce new contact acceleration that the formula cannot
observe:

| Action | Velocity model RMSE | Persistence RMSE |
|---|---:|---:|
| Chase | `0.56305 m/s` | `0.12969 m/s` |
| Fast chase | `0.76000 m/s` | `0.29370 m/s` |
| Lateral chase | `0.38098 m/s` | `0.15057 m/s` |
| Idle | `0.04775 m/s` | `0.46114 m/s` |
| Retract | `0.04775 m/s` | `0.46114 m/s` |

## Decision

No joint state-contact envelope is accepted. Composition is blocked because one
required state quantity loses authority on the shared action-conditioned task.
The valid contact result does not lend authority to velocity, and impulse stays
absent and invalid.

## Scientific interpretation

A future action is not merely a policy input; it is a causal intervention on the
transition. An idle-calibrated decay law can predict passive motion but cannot
predict velocity after an actuator creates a new collision. The next model must
condition velocity on the commanded action and anticipated contact mechanism,
then earn authority on untouched action-conditioned episodes.

## Next falsifiable step

Preregister and train a source-only action-conditioned velocity transition on
Round 40. Compare it against both persistence and the frozen passive analytic
formula, retain an exact passive fallback, and validate on unseen friction before
returning to joint composition.
