# Round 180 — Uncertainty-Aware Causal Persistence

Calibration uncertainty now propagates into a conservative interval around each
causal-persistence estimate. A branch is merge-eligible only when its complete
interval lies in one frozen persistence bin and it carries neither retained risk
nor irreversibility. Boundary-crossing and hazardous branches remain distinct.

Wider uncertainty never increases merge eligibility. The bound is mathematically
valid under the declared independent error limits, but those limits remain
analytical rather than physically validated.
