# Round 311: corrected ordered-axis rotation-state estimation

## Result

**FAIL — 9/10 sealed gates. Rotation-state promotion remains withheld.**

Ordered distinct axes now use exactly four proper sign symmetries. Ordinary
constant-angular-velocity error is `1.55e-14 rad/s`, transient error is
`0.000362 rad/s`, maximum orientation step is `0.0200 rad`, and frame covariance
passes modulo valid signs. Degeneracy abstention, occlusion covariance, replay,
tensor reconstruction, retirement, hashes, and nongranting behavior pass.

The corrected next-interval collision gate still fails. A first orientation
sample contains no angular-velocity information, but the estimator contracts
angular covariance anyway. The second orientation receives only a `2/3` gain,
estimating `104.546 rad/s` instead of `157.080 rad/s`; rotating safety therefore
permits the action that should be rejected.

Round 312 must retain prior angular uncertainty after the first orientation and
allow contraction only after a second identifiable observation creates a finite
difference.
