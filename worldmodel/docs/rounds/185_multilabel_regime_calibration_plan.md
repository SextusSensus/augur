# Round 185 — Multi-Label Regime Calibration Plan

Calibrate each overlapping regime score independently with five frozen histogram
bins and Laplace smoothing. Calibration reads only the calibration split. Report
held-out raw and calibrated Brier score, expected calibration error, per-regime
recall, and joint label-set retention.

The safety threshold for each regime is the minimum calibrated value observed
for a positive calibration label. Maximum-bound uncertainty composition remains
unchanged; calibrated probabilities may decide plausibility but never average
or dilute regime bounds.
