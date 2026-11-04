# Round 181 — Covariance-Aware Persistence Uncertainty Plan

Estimate the calibration residual covariance over
\([x,y,v_x,v_y]\), estimate positive lag-one temporal correlation, and propagate
uncertainty through persistence gradient \(g\):

\[
B_{0.90}=z_{0.95}\,\kappa_t\sqrt{2g^T\Sigma g},
\qquad
\kappa_t=\sqrt{1+\frac{2\rho_1}{1-\rho_1}}.
\]

The factor two represents branch-reference differencing. The covariance must be
symmetric positive semidefinite. Frozen held-out marginal coverage must be at
least 90%. A diagonal-covariance ablation must expose the consequence of ignoring
cross-axis dependence.
