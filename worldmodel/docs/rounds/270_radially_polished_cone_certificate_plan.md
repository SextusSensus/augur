# Round 270 Plan: Radially Polished Cone Certificate

Round 269 recovers all convex candidates but one misses the tighter Coulomb gate.
Round 270 preregisters an opt-in repair that leaves all earlier default paths and
negative evidence unchanged.

Only when SLSQP reports unsuccessful termination, uniformly scale its complete
tangent vector by

`theta=min(1,min_i r_i/||x_i||)`

and move an additional `1e-12` relative distance into the cone when contraction
is needed. The product of disks is then feasible. Uniform contraction is a convex
combination with zero; coupled normal half-spaces remain feasible up to their
separately checked numerical margin. Recompute constraint values, active sets,
NNLS multipliers, KKT residuals, world impulses, normal velocities, and direct/
analytic energy from the polished coordinates. No pre-polish certificate survives
by assumption.

Replay the identical Round 268/269 500-graph population. Preregister exact
preservation of the 497 optimizer-success outputs, recovery of cases
`212,438,463`, cone/tangency/normal residuals under `2e-8`, KKT residuals under
`2e-6`, no positive energy, no degradation beyond `2e-6` from the unpolished
convex objective, ray dominance, random feasible oracles, equivariance, internal
wrench cancellation, impossible-certificate abstention, replay/mode accounting,
and nongranting authority.

Joint normal/tangent optimization, persistence, large friction graphs, collision
discovery, hardware safety, and execution authority remain outside scope.
