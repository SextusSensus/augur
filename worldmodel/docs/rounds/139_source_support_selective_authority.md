# Round 139: Source-Support Selective Uncertainty Authority

Date: 2026-08-09  
Result: **rejected; 7/8 gates passed**  
Evidence: `data/round-139-source-support-selective-authority.json`

Round 139 freezes the rejected Round 138 predictor and sets a binary authority
threshold of `4.66433` from the finite-sample `0.90` quantile of disjoint-source
support distance. It issues the unchanged bounded interval inside that boundary
and explicitly abstains outside. Authority decisions, features, points, and
interval sets remain exactly reflection invariant.

Selective pooled behavior improves substantially. Source-calibration authorized
coverage is `0.95686` at `90.14%` retention. Sealed-transfer authorized coverage
is `0.91381` at `89.17%` retention. Abstained transfer rows have `7.79x` the
joint-error rate of authorized rows, demonstrating that support distance carries
real authority information. All solver retentions exceed the frozen `0.70`
minimum.

The selective checkpoint is still rejected. Worst-solver authorized coverage is
`0.83688`, below `0.85`. Cone-off solvers retain `78.33%` of their rows but fall
to approximately `0.837-0.839`, whereas cone-on solvers retain every row and
reach `0.97315`. Friction `0.20` retains `68.33%` with only `0.76016` minimum
coverage. Authorized no-contact impulse coverage is `0.76834`.

Support abstention removes the most extreme failures but does not repair a
structured low-friction/no-contact error. Round 140 must expand and audit source
physics around low friction while separating geometrically unreachable contact
from actual contact. It must diagnose whether the remaining failure is an
incorrect noninteraction mean or missing low-friction contact support before
another point or uncertainty model is trained.

