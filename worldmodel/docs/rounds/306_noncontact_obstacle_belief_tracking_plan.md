# Round 306 preregistration: noncontact obstacle-belief tracking

## State estimator

Track each noncontact obstacle with Gaussian center/velocity state
`x=[c,v]`, covariance `P`, spherical extent mean/variance, persistent identity,
age, and missed-frame count. Predict with the constant-velocity transition

`x+ = [[I,dt I],[0,I]] x`, `P+ = F P F^T + Q`.

Associate center observations by deterministic gated Mahalanobis distance, then
perform a Kalman center update and scalar extent update. During missing frames,
propagate state and grow covariance. Emit conservative obstacle beliefs while
`missed_steps <= maximum_missed_steps`; retire older tracks explicitly.

## Acceptance gates

1. Reject malformed clocks, detections, covariance, extent, identities, and
   tracker policies.
2. Maintain two stable identities through crossing-free motion, shuffled input,
   and two-frame occlusions.
3. Demonstrate covariance growth during occlusion and contraction on reacquisition.
4. Bound center, velocity, and radius estimation errors against sealed truth.
5. Preserve deterministic association and exact replay under detection reversal.
6. Preserve rigid-frame covariance of means/covariances and identity histories.
7. Retire tracks exactly after the declared missed-frame horizon.
8. Emit beliefs in the exact Round 305 swept-volume obstacle contract.
9. Drive a real swept-volume intervention from tracked belief without manual
   center, velocity, covariance, or radius input.
10. Preserve isolation, source hashes, and nongranting authority.

Passing establishes finite-sequence spherical noncontact belief tracking for the
declared observation model. It does not establish raw sensor drivers, arbitrary
data association, non-spherical shape inference, long occlusion recovery,
semantic object classes, hardware safety, or authority.
