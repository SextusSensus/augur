# Round 360 preregistration: interval-Taylor geometry remainder

## Motivation

ABI v29 is exact for affine residual rate and conservative when one first-derivative
box encloses the whole interval. It cannot express changing residual curvature or show
how subdivision tightens a nonlinear trajectory. Round 360 will study a second
derivative enclosure $K\supseteq\ddot Q$ and the cubic integral remainder.

## Proposed model

For capture values $Q_0$, $J_0=\dot Q(0)$, elapsed interval $D_t$, and
$K\supseteq\ddot Q$ over the full interval:

$$
\Delta G_Q=Q_0D_t+\tfrac12J_0D_t^2+\tfrac16KD_t^3.
$$

The ABI must distinguish capture derivative $J_0$ from the complete-interval
derivative box used by ABI v29 and bind every derivative order to one epoch/frame.

## Preregistered gates

1. independent endpoint reference for signed interval cubes;
2. exact reduction to ABI v29 at $K=[0,0]$;
3. sampled quadratic residual-rate trajectory enclosure;
4. subdivision enclosure and a nonlinear tightening diagnostic without a universal
   convergence claim;
5. affine ABI-v29 negative control excluding an admissible curved endpoint;
6. hybrid-event abstention;
7. derivative-order, epoch, frame, unit, provenance, calibration, and validity binding;
8. malformed/capacity/alias atomic failure;
9. permutation and common-basis covariance;
10. downstream rollback, replay, allocation, package, C17, timing, and authority.

## Claim boundary

Passing will remain conditional on caller-declared derivative enclosures. It will not
prove derivative truth, arbitrary smoothness, correlation tightness, event timing,
WCET, hardware safety, deployment, or authority.
