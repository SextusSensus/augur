# Round 41: Force-Bearing Contact Target

Date: 2026-08-09  
Result: **passed (10/10 gates)**  
Evidence: `data/round-41-force-bearing-contact.json`

## Accepted result

Round 41 defines force-bearing contact as forecast normal impulse greater than
or equal to `1e-6 N·s`. It regenerates the exact Round 40 trajectories and
changes only the target semantics.

Geometric contact remains a separate diagnostic. A geometric-only event has a
PyBullet contact point but impulse below the force-bearing threshold.

## Balance and interventions

| Split | Force-bearing prevalence | Geometric contacts | Geometric-only events |
|---|---:|---:|---:|
| Fit | 51.0% | 111 | 9 |
| Selection | 51.0% | 56 | 5 |
| Calibration | 51.0% | 56 | 5 |
| Interpolation | 48.3% | 35 | 6 |

Across every role, fast chase has 100% force-bearing contact and retract has 0%.
Every friction level contains both positive and negative force-bearing examples.

Twenty-five geometric-only events prove that the distinction is empirical, not
merely terminological.

## Artifact semantics

The immutable artifact binds:

- threshold: `1e-6 N·s`;
- inequality: greater than or equal;
- unit: `N_s`;
- semantic version: `force-bearing-contact/1.0`;
- exact Round 40 dataset identity.

All positive labels meet the threshold, all negatives fall below it, and no
geometric-false episode is force-bearing. Inputs contain neither contact label
nor future impulse, friction, or mechanism descriptor.

## Scientific consequence

The contact substrate is now suitable for training two linked outputs:

1. probability of force-bearing contact; and
2. impulse magnitude and uncertainty conditional on force-bearing contact.

Geometric contact prediction should remain a separate future problem.

## Claim boundary

Accepted: **a force-bearing contact intervention substrate suitable for
occurrence and impulse-model research**.

Not accepted: a contact predictor, calibrated probability, impulse forecast,
action policy, hardware behavior, or safety guarantee.
