# Round 218 Plan: Condition-Supported Forecasting

The Round 217 residual extrapolator has no distribution-shift detector. Before
solving, compute three observable, dimensionless CSR diagnostics:

- maximum normalized off-diagonal row coupling
  `max_i sum_(j!=i)|A_ij|/A_ii`;
- diagonal spread `max_i A_ii/min_i A_ii`;
- maximum nonzero off-diagonal graph degree.

Freeze an axis-aligned support envelope from source graphs, with a preregistered
10% numerical margin. Fit the remaining-work safety multiplier only on those
source solves. A matrix outside any envelope bound must return
`abstained_unsupported_condition` before the residual pilot, with no impulses or
dual state. A supported matrix retains Round 217's pilot and budget behavior.

Require source containment and zero source forecast underestimation, supported
held-out topology/conditioning acceptance, tight-budget early refusal, recovery
of that same case with more terms, unsupported diagonal-spread and coupling
refusal before pilot work, deterministic signatures/replay, exact accounting,
bounded accepted constraints, invalid-envelope rejection, and nongranting output.

This box support rule is an engineering safety contract, not a proof that every
matrix inside the box shares a convergence rate. It does not establish calibrated
success probability, wall-clock latency, friction, simulation transfer, hardware,
or deployment authority.
