# Round 315 preregistration: adaptive rotational model-mismatch monitoring

Round 314 validates constant angular acceleration under its declared model. The
next boundary is not another unconstrained derivative. It is detecting when the
constant-velocity or constant-acceleration hypothesis no longer explains the
observations, then widening the reachable orientation set or abstaining.

Implement an innovation monitor on `SO(3)` using the geodesic residual between
the observed orientation and each model's one-step prediction. Normalize the
residual by propagated orientation uncertainty. Require deterministic selection
among constant orientation, constant angular velocity, constant angular
acceleration, and an explicit mismatch state. Model complexity may increase only
after sufficient history and evidence; it must decrease after a stable dwell
period rather than oscillating at every sample.

The sealed harness must preregister and test:

1. exact reduction on zero, constant-velocity, and constant-acceleration motion;
2. an unseen piecewise-acceleration/jerk trajectory that violates the fitted
   constant-acceleration envelope;
3. mismatch detection before a nominal model can issue an unsafe proposal;
4. conservative covariance or reachable-angle inflation while mismatched;
5. recovery only after a declared consecutive-inlier dwell period;
6. replay determinism, global-frame covariance, occlusion behavior, retirement,
   immutable evidence hashes, and non-granting authority.

Passing may establish finite-horizon model-mismatch detection for the declared
synthetic rotational family. It cannot establish arbitrary dynamics, calibrated
real sensor residuals, partial-view perception, hardware safety, or authority.
