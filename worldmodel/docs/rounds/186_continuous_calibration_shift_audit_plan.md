# Round 186 — Continuous Calibration Shift Audit Plan

Fit a monotone isotonic calibrator for each overlapping regime using only the
calibration split. Audit separate benign covariate shift and harmful concept
shift. Every regime must have held-out ECE no greater than 0.05; otherwise the
entire membership-calibration layer abstains. Maximum-bound safety composition
is never replaced by expected-bound averaging.
