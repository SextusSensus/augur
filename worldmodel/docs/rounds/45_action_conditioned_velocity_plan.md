# Round 45 Action-Conditioned Hybrid Velocity Plan

Date preregistered: 2026-08-09  
Status: **preregistered before model-result inspection**

## Question

Can a source-trained, action-conditioned residual repair Round 44 velocity
failure while retaining the accepted passive analytic transition when
force-bearing contact is unlikely?

## Frozen data roles

Regenerate the exact Round 40 episodes and use the frozen Round 41 target and
Round 43 occurrence model. Fit velocity weights only on `fit`. Select controls
through five leave-one-source-friction-out folds within `fit`. Keep `selection`
and `calibration` as untouched source audits and `interpolation_test` as the
unseen-friction audit. No role may be reassigned.

## Hybrid model

The base prediction is the frozen finite-difference passive velocity formula.
The learned output is a residual multiplied by the frozen force-contact
probability. Its observable features are forecast-start velocity, pulse
velocity, future command, command-minus-start velocity, forecast-start object
position, and passive predicted velocity. No friction label, action name,
target, future contact label, future impulse, or future telemetry is an input.

Candidate ridges are `[1e-6, 1e-4, 1e-2, 1, 100, 10000]`; residual blends are
`[0.25, 0.5, 0.75, 1.0]`. Select the smallest worst-fold RMSE ratio to the better
of persistence and passive physics, breaking ties by smaller blend then larger
ridge. Fit the final checkpoint on all source-fit episodes only.

## Frozen gates

1. exact Round 40, 41, 43, and 44 lineage and frozen occurrence identity;
2. declared finite dimensional inputs with future action but no leakage;
3. every candidate has five disjoint leave-one-friction-out folds and exact
   frozen-objective selection;
4. final velocity checkpoint uses selected controls and source fit only;
5. source selection RMSE improves at least 10% over the better baseline;
6. source calibration RMSE improves at least 10% over the better baseline and
   grants velocity authority;
7. unseen-friction RMSE improves at least 10% over the better baseline;
8. idle and retract are no worse than 5% above passive physics, while the three
   chase-family actions each beat persistence on unseen friction;
9. malformed checkpoints, invalid probabilities, missing commands, horizon,
   target/friction/future-result injection, nonfinite input, and changed
   occurrence/checkpoint identities are refused;
10. checkpoint, folds, predictions, metrics, refusals, and core evidence
    reproduce byte-identically in another process while prior artifacts remain
    unchanged.

## Claim boundary

Passing supports action-conditioned velocity prediction on the Round 40
short-horizon friction task. It does not yet create the joint state-contact
contract or establish impulse, rollout, policy, hardware, or safety authority.

## Planned artifacts

- `src/action_velocity_model.py`;
- `configs/round45_action_conditioned_velocity.json`;
- `checkpoints/round-45-action-velocity-v0_1.json`;
- `experiments/45_action_conditioned_velocity_harness.py`;
- `data/round-45-action-conditioned-velocity.json`;
- `docs/rounds/45_action_conditioned_velocity.md`.
