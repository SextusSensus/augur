# Round 76: Closed Recursive Rollout

Date: 2026-08-09  
Result: **rejected (5/10 gates passed)**  
Evidence: `data/round-76-closed-recursive-rollout.json`

## Audit

Each context begins from one recorded root. All later robot states are advanced
from commanded velocity, while object state, contact, impulse, and temporal
memory come exclusively from Round 75 outputs. The support contract is checked
before every step; no recorded non-root state or outcome is used for prediction.
All 3,192 branches and all three-action sequences remain supported.

## Closed-rollout results

| Quantity | Calibration improvement by depth 0/1/2 | Unseen improvement by depth 0/1/2 | Gate |
|---|---|---|---|
| Position | 69.29% / 25.43% / -51.48% | 66.31% / 21.68% / -53.97% | fail |
| Velocity | 50.22% / 30.81% / -4.63% | 48.65% / 40.69% / 6.68% | fail |
| Impulse | 50.75% / 36.42% / 22.77% | 58.83% / 29.64% / 17.16% | fail |
| Contact balanced accuracy | 100% / 88.23% / 82.77% | 100% / 86.71% / 80.50% | fail |

Maximum depth-2/root RMSE growth is `3.90x` for position and `1.54x` for
velocity; the position limit is `2.50x`.

## Planning consequences

First-action agreement is 50.00% calibration and 55.56% unseen, so calibration
misses its 60% gate. Mean normalized oracle regret remains low at 0.0933 and
0.0761, respectively. The model often chooses a different but near-optimal
first action.

## Scientific interpretation

Round 75's teacher-forced success does not survive recursive distribution
shift. Small position and contact errors alter subsequent geometry, routing,
and memory. Complete range support is not recursive accuracy. Training must
include model-reachable source states without reading unseen outcomes.

## Claim boundary

No closed recursive rollout or learned planning authority is accepted. Round
75's teacher-forced claim remains valid. No policy, hardware, safety, broad
robotics, or deployment claim follows.

## Identities

- core SHA-256: `7ab8f40c68dfc49b2af5c323b1ce59b677896d773c189a73c490f0821a326bbd`;
- evidence SHA-256: `37474971d55453d978d463d3d32ad789f3233a19b5cff5917fb594f6ae0bd1bd`.

## Next falsifiable step

Use source-only scheduled replacement of recorded parent state by generated
state. Require depth 1-2 gains without degrading root or Round 75 teacher-forced
authority.
