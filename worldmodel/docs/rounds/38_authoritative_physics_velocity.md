# Round 38: Authoritative Physics Velocity Contract

Date: 2026-08-09  
Result: **passed (10/10 gates)**  
Evidence: `data/round-38-authoritative-physics-velocity.json`

## Accepted result

Round 38 promotes the validated Round 34 finite-difference predictor into the
consumer-enforced forecast contract with explicit `authoritative_physics`
provenance. The component is bound to its formula, protocol, durations, support
ranges, speed envelope, dataset, and evidence identities.

Existing `authoritative_model` semantics remain unchanged. Consumers accept
either authoritative provenance when `valid=true` and refuse rejected or
insufficiently validated quantities.

## Measurements

| Split | Coverage | Physics RMSE | Persistence RMSE | Improvement |
|---|---:|---:|---:|---:|
| Source selection | 100% | `0.096418 m/s` | `0.417999 m/s` | 76.9% |
| Source calibration | 100% | `0.096418 m/s` | `0.417999 m/s` | 76.9% |
| Friction interpolation | 100% | `0.043625 m/s` | `0.459364 m/s` | 90.5% |

Every valid estimate lies inside fit-derived support and the `2 m/s` envelope.
Synthetic support violations are invalid and return the exact forecast-start
velocity placeholder. Consumers refuse those placeholders.

## Architectural consequence

The world-model system is explicitly hybrid. Learned components are used where
they transfer and earn authority; analytic physics is used where it provides
stronger validated structure. This is consistent with the project's goal of
deep mathematical and physical reasoning rather than learning every mapping by
force.

## Claim boundary

Accepted: **an authoritative analytic velocity component on the Round 34
short-horizon simulated friction substrate**.

Not yet accepted: one unified task with simultaneous authoritative position and
velocity, arbitrary mechanisms, long horizons, causal action reasoning,
hardware behavior, safety, or cross-robot generalization.
