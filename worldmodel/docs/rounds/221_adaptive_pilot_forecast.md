# Round 221: Adaptive Residual-Pilot Forecasting

Result: **PASS**, 13/13 gates.

Cumulative checkpoints at `40,80,160,320` sweeps make all 120 disjoint
calibration work ratios finite. The 95% upper order factors are `1.92063` for
low-degree, `1.4` for compliant-cycle, and `1.54167` for near-rigid-cycle cases.
Only four of 180 untouched evaluation cases require the 80-sweep checkpoint; all
others resolve at 40 and none require 160 or 320.

Empirical coverage is `95.0%` over 60 low-degree cases, `93.02%` over 43
compliant-cycle dispatches, and `97.40%` over 77 near-rigid dispatches. Exact
one-sided 95% lower bounds are `87.58%`, `82.94%`, and `92.05%`; corresponding
optimism upper bounds are `12.42%`, `17.06%`, and `7.95%`. Median forecast
inflation is `1.55x`, `1.26x`, and `1.53x`.

Eight forecasts underestimate required work. Every diagnostic intermediate-
budget solve exhausts its budget and returns no impulses or dual state. Thus the
forecast is a compute-planning aid layered over fail-closed physics, not an
authorization boundary by itself. Population statements are conditional on the
three analytical generators and do not establish exchangeability in real robot
environments, friction, elapsed-time latency, simulator transfer, or hardware
authority.
