# Round 39: Unified Learned-Position and Analytic-Velocity State

Date: 2026-08-09  
Result: **passed (10/10 gates)**  
Evidence: `data/round-39-unified-state-contract.json`

## Accepted result

Round 39 is the first accepted simultaneous position-and-velocity forecast on
one shared episode, horizon, support artifact, and consumer-enforced state
contract.

- Position provenance: `authoritative_model`.
- Velocity provenance: `authoritative_physics`.
- Shared horizon: `0.1 s`.
- Joint validity requires both quantities.

The position model was selected through five leave-one-friction-out folds and
fit on source fit only. Source calibration independently granted position
authority. The velocity formula and Round 38 artifact remained unchanged.

## Measurements

| Split | Joint coverage | Position RMSE | Position persistence | Velocity RMSE | Velocity persistence |
|---|---:|---:|---:|---:|---:|
| Selection | 100% | `0.001428 m` | `0.058813 m` | `0.096418 m/s` | `0.417999 m/s` |
| Calibration | 100% | `0.001428 m` | `0.058813 m` | `0.096418 m/s` | `0.417999 m/s` |
| Interpolation | 100% | `0.002949 m` | `0.056673 m` | `0.043625 m/s` | `0.459364 m/s` |

On interpolation, learned position improves over persistence by 94.8%, and
analytic velocity improves by 90.5%. All thirty interpolation states are jointly
valid.

## Contract and identity

The composition binds the learned position checkpoint and authority, analytic
velocity artifact, shared support, horizon, and per-quantity envelopes. A
consumer requesting both position and velocity succeeds only when both are
valid. A deliberately partial state is refused.

Target, friction, descriptor, regime, and future injection are refused. Changed
composition identities, horizon mismatches, nonfinite inputs, and partial-state
consumption are also refused.

## Scientific importance

This is a small but genuine hybrid world-model state transition: it predicts
where an object will be and how fast it will be moving from structured physical
context. The result combines learned statistical structure with explicit
mechanics instead of requiring one method to solve every quantity.

## Claim boundary

Accepted: **a unified learned-position plus analytic-velocity state forecast on
one short-horizon simulated friction task**.

Not accepted: action selection, contact-state output, uncertainty calibration,
long-horizon rollout, arbitrary mechanisms, hardware behavior, safety,
multi-body scenes, or cross-robot generalization.
