# Round 137: Observable Risk-Scaled Equivariant Uncertainty

Date: 2026-08-09  
Result: **rejected; 6/8 gates passed**  
Evidence: `data/round-137-observable-risk-scaled-uncertainty.json`

Round 137 fits three positive residual-scale heads on 6,480 rows from source
frictions `{0.10, 0.55, 1.10}`, calibrates normalized residuals on 4,320
disjoint rows from `{0.30, 0.80}`, and opens 6,480 sealed rows from
`{0.20, 0.65, 0.95}`. Inference uses 27 pre-execution, reflection-invariant
state, latent, point-prediction, and planned-action features. Solver identity,
friction labels, realized contact, targets, rewards, and future fields remain
excluded.

The structural experiment succeeds. Role isolation, immutable lineage,
fail-closed schemas, effective initialization, and child-process reproduction
all pass. Point, feature, and interval reflection errors are exactly `0.0`.
Source-calibration minimum coordinate coverage is `0.90069`, and the worst
solver transfer minimum is `0.86204`, above its frozen `0.85` floor.

The uncertainty authority is nevertheless rejected. Pooled transfer velocity-x
coverage is `0.88194`, below `0.90`. Friction `0.20` has minimum coverage
`0.79722`, while `0.65` and `0.95` reach `0.90556` and `0.91389`. Contact cases
fall to `0.86899`. The highest predicted-risk decile produces radii as large as
`21.35038 m/s` but still reaches only `0.83179` minimum coverage. This violates
both sealed coverage and the preregistered nonvacuous-width authority.

The negative result is specific: continuous observable scaling is useful, but
an unbounded linear log-scale does not order transfer risk reliably. Round 138
must test bounded nonlinear conditional quantiles with source-only model
selection and disjoint conformal correction. It may use the same invariant
features, but it may not read solver identity, friction labels, realized
contact, or transfer outcomes at inference.

