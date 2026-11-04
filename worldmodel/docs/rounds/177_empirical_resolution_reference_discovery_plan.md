# Round 177 — Empirical Resolution and Reference Discovery Plan

Physical position and velocity scales will be estimated only from repeated
calibration observations using a robust median absolute deviation rule. The
resulting estimator is frozen before held-out use. Within each task and action,
the causal reference will be the deterministic trajectory medoid minimizing
summed dimensionless distance to the other same-action trajectories.

The experiment must refuse singleton repeat groups, zero/noisy-degenerate
scales, non-finite measurements, unit changes, and estimator identity tampering.
Analytical repeated measurements test mechanics only, not real sensor noise.
