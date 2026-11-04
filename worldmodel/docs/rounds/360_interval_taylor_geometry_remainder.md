# Round 360: interval-Taylor geometry remainder

## Result

Accepted: **PASS, 10/10 sealed gates**. Canonical evidence is
`data/round-360-interval-taylor-geometry-remainder.json`; package 0.30.0 passes
**33/33** native tests.

## Mathematical result

ABI v30 separates the capture residual rate $Q_0$, capture residual derivative
$J_0=\dot Q(0)$, and a complete-interval curvature enclosure
$K\supseteq\ddot Q$. Its correction is

$$
\Delta G_Q=Q_0D_t+\tfrac12J_0D_t^2+\tfrac16KD_t^3.
$$

This distinction is normative. ABI v29's derivative box encloses $\dot Q$ throughout
an interval; it is not automatically a capture derivative. ABI v30 therefore
byte-replays ABI v27 and binds $J_0$ and $K$ through a new derivative-order contract.
At $K=[0,0]$ with the same capture derivative, corrected gaps exactly reduce to ABI
v29.

## Evidence

An independent signed-cubic endpoint reference and exhaustive endpoint sampling
enclose quadratic residual-rate trajectories. Exact one/two/four/eight subdivision
matches the analytic terminal value. A local curvature-width diagnostic decreases by
a factor of four per bisection for the tested model; this is a diagnostic, not a
universal convergence claim. Omitting the cubic term excludes an admissible endpoint.

Hybrid crossings abstain. Derivative order, epoch, frame, units, provenance,
calibration, validity, nonfinite/order, capacity, and alias controls fail atomically.
Permutation, common-basis covariance, 32 byte replays, allocation scanning, C17 ABI,
package metadata, five downstream rollback injections, and 33 native tests pass.

## Claim boundary

This result is conditional on caller-declared derivative enclosures and smoothness over
the complete interval. It does not prove geometry or derivative truth, arbitrary
smoothness, dependency-tight bounds, adaptive convergence, event localization,
perception, WCET, hardware safety, deployment, or execution authority. The project
remains incomplete.
