# Round 313: angular-acceleration beliefs and sweeps

## Result

**FAIL — 8/10 sealed gates. Angular-acceleration promotion is withheld.**

One/two/three-pose statuses, ordinary acceleration and endpoint-velocity
accuracy, continuity, replay, frame covariance, zero-acceleration reduction,
retirement, hashes, and nongranting behavior pass. Ordinary acceleration error
is `1.99e-11 rad/s²`.

Two failures remain. First, acceleration covariance grows during occlusion but
does not contract on the first reacquired pose. This is correct evidence that one
reacquired interval velocity cannot re-establish acceleration; two consecutive
post-occlusion velocity observations are required.

Second, the accelerated collision fixture rotates only about `51°`. For a thin
ellipse, collision depends on both long- and short-axis coordinates; this angle
still leaves a large quadratic margin. The corrected fixture must rotate close
to `90°`, with constant velocity remaining safely below that angle.

Round 314 will add an explicit reacquisition velocity streak and correct the
analytic ellipsoid geometry.
