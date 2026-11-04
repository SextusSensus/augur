# Round 359: bounded varying geometry residual

## Result

Accepted: **PASS, 10/10 sealed gates**. Canonical evidence is
`data/round-359-bounded-varying-geometry-residual.json`; the native package passes
**32/32** tests.

## Mathematical boundary

ABI v29 models a capture-epoch residual rate $Q_0$, expressed in the authoritative
horizon contact frame, and an independently declared complete-interval derivative
enclosure $J\supseteq\dot Q$. It advances the ABI-v25 transported gap by

$$
G_{29}=G_{25}+(Q_0\otimes D_t)+\tfrac12(J\otimes D_t^2).
$$

ABI v25 acceleration is not reused as $J$: it owns point-velocity transport, whereas
$J$ owns changing-geometry residual curvature. ABI v29 byte-replays ABI v27 directly.
It does not consume an ABI-v28 certificate because ABI v28's constant-residual
declaration would contradict a nonzero derivative. When $J=[0,0]$, ABI v29 exactly
reproduces ABI v28's corrected gaps.

## Evidence

Independent interval endpoints and sampled affine residual trajectories are enclosed.
One/two/four/eight exact subdivisions reach the same analytic terminal value. A
first-order-only correction excludes an admissible endpoint, establishing that the
quadratic remainder is necessary. Large remainders crossing hybrid thresholds abstain.

Identity, provenance, frame, epoch role, units, calibration, validity interval,
nonfinite/order, capacity, top-level alias, and deep alias controls fail atomically.
Declaration permutation and scalar common-basis covariance pass. Thirty-two byte
replays, allocation scanning, package metadata, C17 layout, and five ABI-v23 rollback
fault injections pass.

## Claim boundary

This establishes a conservative enclosure conditional on declared $Q_0$ and $J$
boxes over the complete interval. It does not establish derivative or geometry truth,
non-affine tightness, correlation preservation, event localization, perception,
calibration truth, WCET, hardware safety, deployment, or execution authority. The
overall project remains incomplete.
