# Round 305: corrected swept-volume covariance evidence

## Result

**PASS — 10/10 sealed gates. Uncertain spherical swept-volume safety is accepted.**

The Round 304 source is hash-frozen. Cross-frame covariance now compares force
and torque tensors instead of library-local action names. Base `force_+00` and
rotated `zero` have exactly identical physical wrenches (`0.0` tensor error).

The near-obstacle intervention, analytic segment minima, midpoint collision,
uncertainty inflation, unsafe and physics abstention, all 120 safe decisions,
bounded work, replay, evidence hashes, and nongranting authority pass unchanged.
Round 304 remains historical negative evidence.

This accepts continuous-segment clearance only for declared uncertain spherical
obstacle beliefs over finite scenarios. Shape reconstruction, nonconvex robot
geometry, occlusion completeness, longer-horizon prediction, latency robustness,
hardware safety, and execution authority remain open.
