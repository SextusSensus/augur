# Round 147: Reserved Off-Grid Transition Validation

Date: 2026-08-09  
Result: **accepted off-grid one-step transfer; 9/9 gates passed**  
Evidence: `data/round-147-reserved-off-grid-transition-validation.json`  
Evidence SHA-256: `db50f91c77780c50a93d0546eda11cb1738af37a3b163a35e2c6033b76e64aae`

Round 147 generates the three reserved frictions `{0.1775,0.2075,0.2275}` only
after the Round 146 checkpoint is frozen. The resulting 40.36 MB population
contains 6,480 programs and 64,800 complete causal transitions across all 18
solver/cone/friction groups. Every effective initialization is acknowledged.
Two fresh-process materializations are byte-identical at SHA-256
`052160411ebd0668d3bd92328f0d0913b801adef14a4287b4d1c2b0eb94b2ea3`;
the reproduction proof hashes to
`6c765d061d750c22d93195311613dc9b545a8716d1835b76c84ab00f301970cb`.

The unchanged Round 146 checkpoint reaches minimum marginal coordinate
coverage `0.91199` overall and `0.88889` in the worst individual
solver/cone/friction group, above frozen thresholds `0.90/0.85`. Joint
five-coordinate coverage is `0.82205`.

Off-grid 2D displacement RMSE is `0.03101 m`, versus `0.04848 m` for constant
motion. Velocity RMSE is `0.18369 m/s`, versus `0.29878 m/s`. Contact Brier is
`0.09493`, versus `0.18378` for the frozen fit-prevalence baseline; precision
and recall are `0.77890/0.73402`. All 34,442 certified noninteraction steps have
exact target and predicted zero impulse. Prediction, interval, contact, and
certificate reflection errors remain exactly zero.

No training, calibration, threshold selection, model repair, controller, or
recursive rollout is executed. This accepts one-step off-grid transition
authority only; it does not establish recursive world-model stability.

