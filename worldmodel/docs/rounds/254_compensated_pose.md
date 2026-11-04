# Round 254: Compensated Lie-Group Pose State

Result: **FAIL**, 9/10 gates.

Explicit Kahan compensation repairs the exact Round 253 translation case at its
unchanged threshold: error falls from `4.81e-13` to `4.44e-16`. SO(3) residual,
analytic reductions, composition, frame equivariance, replay, compensation
provenance, refusal, and nongranting gates pass.

The broader 100,000-step mixed-scale `math.fsum` gate fails. Naive accumulation
has error `6.30e-10`; Kahan compensation reduces it by more than three orders of
magnitude to `2.76e-13`, but the preregistered threshold is `2e-13`. The threshold
is preserved and this round remains negative.

The next repair requires a stronger streaming floating-point expansion or exact
summation method. Spatial wrench/inertia dynamics, collision detection, action
selection, hardware, and execution authority remain unsupported.
