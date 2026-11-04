# Round 180 — Uncertainty-Aware Causal Persistence Plan

Calibration uncertainty must propagate into causal persistence before branch
compression. If position and velocity errors are bounded by \(u_x,u_v\), the
normalized branch-reference difference has conservative additive bound

\[
B_P=2u_x/s_x+2u_v/s_v.
\]

For estimate \(\hat P\), use
\([\max(0,\hat P-B_P),\hat P+B_P]\). A branch is bin-stable only when both
interval endpoints map to the same frozen persistence bin. Otherwise it must be
retained as a distinct branch. No midpoint-only merging is permitted.
