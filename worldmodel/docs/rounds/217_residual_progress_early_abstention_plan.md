# Round 217 Plan: Residual-Progress Early Abstention

After a frozen `p`-sweep pilot, estimate geometric contraction from residuals at
`floor(p/2)` and `p`. If `q=(r_p/r_mid)^(1/(p-mid)) < 1`, raw required sweeps are
`p + ceil(log(tolerance/r_p)/log(q))`; otherwise infinity. Multiply remaining
work by a conservative factor fixed as 1.1 times the maximum actual/raw ratio on
calibration graphs. No held-out trace may tune it.

If forecast terms exceed the original deadline, return early abstention with no
impulses. Otherwise continue from the pilot iterate under the remaining budget.
Require zero calibration false abstentions, held-out easy acceptance, held-out
hard early abstention using fewer than half the original terms, larger-budget
recovery, exact accounting, deterministic forecast, and accepted residual bounds.
This empirical geometric forecast is not a universal convergence certificate or
wall-clock guarantee.
