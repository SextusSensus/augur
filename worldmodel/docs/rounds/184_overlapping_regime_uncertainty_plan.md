# Round 184 — Overlapping Regime Uncertainty Plan

Produce independent membership scores for contact, low speed, high speed, and
near-boundary conditions from observable features and uncertainty. `non_contact`
is a separate plausible state rather than an exclusive fallback. All regimes
with score at least 0.1 are plausible.

For per-regime persistence bounds \(B_r\), use
\(B=\max_{r:p_r\ge0.1}B_r\). Probability-weighted averaging is an ablation
because it can dilute a low-probability high-consequence uncertainty regime.
Scores are analytical logistic plausibilities, not calibrated probabilities.
