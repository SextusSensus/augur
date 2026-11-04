# Round 102 Plan: Paired Local Physical Effects

Date preregistered: 2026-08-09  
Status: hypothesis, grid, losses, and gates frozen; no fit or external audit evaluated

## Hypothesis

Round 101 predicts the broad terminal physical manifold but misses the small
within-state contrasts that determine action ordering. Reuse its goal-independent
quantity-specific predictor as the absolute baseline. Learn an integrable
per-candidate residual vector whose difference between two sibling programs
matches their observed terminal-outcome residual difference.

For candidate feature map `phi`, correction `r(phi) = W phi + b`, baseline
prediction `y0`, and sibling pair `(i,j)`, minimize

`||(r_i-r_j)-((y_i-y0_i)-(y_j-y0_j))||^2`

plus an absolute consistency term

`lambda * ||r_i-(y_i-y0_i)||^2 + ridge * ||W||^2`.

The pair loss is exactly antisymmetric and the per-item residual representation
makes all predicted pair differences globally integrable. Goals never enter the
learned model; the dimensioned task objective remains analytic.

## Frozen selection

Use the exact Round 99 same-depth population and all 66 unordered pairs inside
each twelve-sibling source group. Cross ridge `{10,100}` with absolute
consistency weight `{0.1,1,10}` for six candidates. Select by worst
leave-one-friction-out ranking regret, then aggregate regret, physical error,
consistency weight, and ridge, subject to source physical error at most `0.50`
and paired state/mechanism ablation degradation of at least `10%`.

The untouched friction-interpolation role is opened only after selection.
Retain Round 101's physical and analytic ranking thresholds, exact population
identity, immutable lineage, strict refusals, antisymmetry/integrability audit,
oracle isolation, and independent-process reproducibility.

Passing authorizes only four-step, offline, goal-independent local physical
effect prediction and analytic ranking on this matched simulator distribution.
It does not authorize closed-loop control, safety, hardware, or deployment.
