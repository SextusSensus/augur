# Round 312: corrected angular-state initialization

## Result

**PASS — 10/10 sealed gates. Identifiable rotation-state estimation is accepted.**

The first identifiable orientation now reports `insufficient_angular_history`,
outputs zero measured angular velocity, and retains prior covariance. Only a
second identifiable orientation may initialize angular velocity from the
`SO(3)` finite difference.

Ordinary angular error is `1.55e-14 rad/s`; maximum transient error is
`1.83e-5 rad/s`. Frame orientation symmetry error is `4.44e-16`. Four proper
sign symmetries preserve ordered triaxial axes, while degenerate shapes continue
to abstain.

The corrected fast pair estimates `155.5396 rad/s` versus `157.0796 rad/s`, an
error of `1.5400 rad/s`. Frozen geometry permits the following rotation-only
sweep; the estimated rotating belief correctly abstains. Round 311 remains
preserved as negative initialization evidence.

This accepts constant-angular-velocity estimation after two identifiable
triaxial observations. Angular acceleration, degenerate-shape orientation,
partial views, deforming objects, hardware safety, and authority remain open.
