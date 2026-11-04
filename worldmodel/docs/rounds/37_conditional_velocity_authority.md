# Round 37: Observable-Region Conditional Velocity Authority

Date: 2026-08-09  
Result: **failed (9/10 gates passed)**  
Evidence: `data/round-37-conditional-velocity-authority.json`

## Experiment

Round 37 froze the Round 36 model and divided source-fit finite-difference
deceleration into five equal-count observable bins. Source calibration granted
learned authority independently per bin when at least five episodes showed a
10% or greater improvement over physics.

Bins zero and four were authorized. Calibration learned coverage was 40%
(16/40). On that subset:

- hybrid RMSE: `0.055183 m/s`;
- physics RMSE: `0.062692 m/s`;
- persistence RMSE: `0.433931 m/s`.

The hybrid improved on physics by 12.0%, satisfying the regional source rule.

## External failure

Only four of thirty interpolation episodes entered an authorized learned region
(13.3% coverage), below the frozen 20% requirement. On those four:

- hybrid RMSE: `0.020448 m/s`;
- physics RMSE: `0.019081 m/s`.

The learned correction was 7.2% worse than physics. The complete conditional
output was also slightly worse: `0.043708 m/s` versus `0.043625 m/s` physics.
The external partial-noninferiority gate failed, so no claim is accepted.

## Interpretation

Source-calibrated regions based on a single observable deceleration magnitude
did not transfer learned-residual advantage to intermediate friction. Regional
source improvement is not sufficient evidence for mechanism interpolation,
even when bin construction avoids labels and targets.

Three consecutive learned-residual approaches have now failed external or
authority gates. The evidence supports a change in direction: treat the strong,
context-only Round 34 physics predictor as the candidate authoritative velocity
component rather than forcing a learned correction. A world model may combine
learned and analytic components; “learned” is not a requirement for every
physical quantity.

## Claim boundary

No conditional learned velocity authority is accepted. Round 34's physics
baseline remains the best validated velocity predictor on this substrate.
No robot action, hardware, safety, or cross-platform claim exists.
