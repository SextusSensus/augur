# Round 183 — Observable Regime Inference Plan

Learn four thresholds using calibration labels only, then infer held-out regime
from contact probability, object speed, workspace margin, and their uncertainty.
Precedence is `near_boundary`, `contact`, `high_speed`, `low_speed`, then
`non_contact`. Inference must not receive residuals, future states, or outcome
errors. If an uncertainty interval crosses any decision threshold, abstain.
