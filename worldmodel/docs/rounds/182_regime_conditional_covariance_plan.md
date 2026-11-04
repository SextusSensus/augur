# Round 182 — Regime-Conditional Covariance Plan

Fit separate covariance models for `non_contact`, `contact`, `low_speed`,
`high_speed`, and `near_boundary`. Each regime requires at least 40 calibration
residuals and at least 20 held-out cases. Every reportable regime must achieve
at least 90% marginal coverage. Unknown and under-supported regimes abstain.

A pooled global model is an ablation, not an allowed fallback, because
heteroscedastic regimes can have incompatible error scales.
