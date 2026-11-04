# Round 40: Contact-Identification Intervention Substrate

Date: 2026-08-09  
Result: **failed (9/10 gates passed)**  
Evidence: `data/round-40-contact-substrate.json`

## Motivation and experiment

The Round 34 contact audit found zero forecast contacts in all 210 episodes, so
training a classifier would have been meaningless. Round 40 created 460 matched
PyBullet interventions. Each five-episode group reconstructed an identical
pre-forecast state and changed only the future command: retract, idle, chase,
fast chase, or lateral chase.

## Successful identification properties

- Fit contact prevalence: 55.5%.
- Selection and calibration prevalence: 56.0%.
- Interpolation prevalence: 58.3%.
- Fast chase minus retract contact-rate effect: 100 percentage points in every
  role.
- Chase-family minus retract mean impulse: approximately `0.148-0.153 N s`.
- All mechanism roles contain contact and no-contact outcomes.
- All 460 simulator seeds are unique.
- Pre-forecast traces are byte-identical across all five actions in every group.
- Maximum kinetic energy remains below `0.257 J`.

## Sole failed gate

PyBullet's `contact.occurred` flag was sometimes true while accumulated normal
impulse was exactly zero. No-contact episodes always had zero impulse, but the
reverse implication failed.

This exposes two distinct physical events:

1. geometric contact-point detection; and
2. force-bearing contact with nonzero impulse.

The preregistered target treated them as equivalent. Because that equivalence is
false in the simulator evidence, Round 40 is rejected despite otherwise strong
balance and intervention results.

## Next hypothesis

Round 41 should preregister force-bearing contact as a separate target, using a
fixed positive impulse threshold chosen before evaluation. Geometric contact may
remain a diagnostic label. Balance, matched action effects, and target
consistency must then be re-evaluated without changing Round 40 evidence.

## Claim boundary

No contact-identification substrate is accepted yet. The matched intervention
design is promising evidence, not an accepted contact target or predictor.
