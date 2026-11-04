# Round 136: Reflection-Paired Program-Conditional Uncertainty

Date: 2026-08-09  
Result: **rejected; 7/8 gates passed**  
Evidence: `data/round-136-program-conditional-uncertainty.json`

Round 136 replaces the Round 135 global radius with eleven source-calibrated
reflection-orbit envelopes covering all fifteen exact programs. It replays the
same 10,800 source and 6,480 sealed transfer rows. Unknown and shortened programs
fail closed, all initializations and reproduction gates pass, and point/set
reflection errors remain exactly `0.0`.

Source minimum coordinate coverage is `0.9025`. Program conditioning reduces
mean transfer displacement width by `0.14146 m` and velocity width by
`0.14330 m/s`; pooled impulse coverage improves from `0.90571` to `0.92037`.
Several programs now exceed the transfer target.

The checkpoint is nevertheless rejected. Pooled longitudinal displacement
coverage remains exactly `0.89444`; worst-solver coverage is `0.79259`. Cone-on
settings reach at least `0.95741`, while every cone-off setting has the same
`0.79259` minimum. Friction `0.20` reaches only `0.83056`, and friction `0.95`
only `0.82361` on its worst coordinate. The minimum pooled coverage gain over
Round 135 is `0.0`.

Program identity captures some heteroskedasticity but not solver/friction shift.
Round 137 must learn an inference-observable, reflection-invariant risk scale
from disjoint source-fit data, then conformally calibrate normalized residuals
on separate source-calibration data. Solver identity and realized contact remain
forbidden inference inputs.
