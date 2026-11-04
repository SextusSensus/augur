# Round 125: Passive-Decay Audit

Date: 2026-08-09  
Result: **accepted diagnostic; 6/6 gates passed**  
Evidence: `data/round-125-passive-decay-audit.json`

Round 125 reconstructed predictions for all 384 frozen zero-goal idle episodes.
No model was fitted and no action was executed. Across the 96 held-out-velocity
rows, realized terminal speed is `0.0000026 m/s`, while the calibrated inertial
model predicts `0.15342 m/s`. Its displacement/velocity RMSE is
`0.11513/0.10924`, versus `0.03232/0.06655` for the old four-action heuristic.
Idle cost MAE is `0.42919` versus `0.03445`, and calibrated/old idle selection
rates are `11.46%/79.17%`.

The exact inertial baseline is dimensionally correct for unforced free motion
without dissipation, but physically incomplete for this substrate. Passive
friction rapidly removes velocity during quiescent chunks. The next intervention
should replace only the quiescent inertial reference with

\[
v(t+T)=e^{-\lambda T}v(t), \qquad
\Delta x=\frac{1-e^{-\lambda T}}{\lambda}v(t),
\]

using source-only selection of nonnegative decay rate `lambda`. Active-action
chunks, learned residual coefficients, gain, features, partitions, and authority
thresholds must remain frozen for the first causal test.
