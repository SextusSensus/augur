# Round 217: Residual-Progress Early Abstention

Result: **PASS**, 12/12 gates.

A fixed 20-sweep pilot estimates geometric residual contraction. Four source
graphs determine a conservative remaining-work multiplier of `1.24644`; no
held-out trace changes it. The easy held-out graph converges in `10,440` of
`100,000` sparse terms. The hard held-out cyclic graph forecasts `87,870` terms
against a `20,000`-term deadline and abstains after only `3,480` pilot terms,
exposing neither impulses nor dual state.

With a separate two-million-term allowance, the identical hard case converges
in `76,038` terms. Accepted constraint residuals remain below `2.60e-10`, term
accounting is exact, replay is deterministic, invalid policies fail closed, and
all outputs remain nongranting. The contraction extrapolation is empirical: it
is not a universal convergence certificate, probability calibration, wall-clock
deadline, real-time result, or hardware authorization.
