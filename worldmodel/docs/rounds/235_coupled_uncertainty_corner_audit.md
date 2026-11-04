# Round 235: Coupled-Contact Uncertainty Corner Audit

Result: **FAIL**, 8/10 gates.

The central physical warning is reproduced and independently observed: solving
only the corners of continuous demand/friction boxes does not generally enclose
interior coupled Coulomb impulses. The frozen source counterexample escapes its
64-corner hull by `0.00229375 N s`. In a disjoint evaluation population, 20 of 80
supported mechanisms contain violations; 259 of 20,000 sampled interiors escape,
with maximum component excess `0.0806632 N s`.

The preregistered population gate nevertheless fails because one of those 20,000
interior point solves exhausts the iteration budget. It is correctly not counted
as a contained state. One additional proposed mechanism is excluded because a
corner solve exhausts its budget. Thus the experiment refutes corner sufficiency,
but does not establish complete point-solver support across the population.

Finite declared hypotheses are semantically different from a continuous box: all
hypotheses can be enumerated, so their computed component hull contains precisely
the returned solver states. That gate fails its frozen `2e-12` numerical equality
threshold with error `7.71485e-11`, consistent with the underlying `1e-10` solver
tolerance but not small enough for the preregistered certificate. Zero-width boxes
match point solves within `1.31e-10`.

Separation, tangent reflection, contact permutation, deterministic replay,
scenario-budget refusal, invalid-input refusal, and nongranting semantics pass.
Continuous corner hulls are explicitly labeled diagnostic and
`continuous_box_certified=false`; they never authorize execution.

This establishes that naive corner reasoning is unsafe for coupled continuous
uncertainty. It does not provide a certified continuous reachable set, universal
solver convergence, uncertain operators, persistent feedback, actuator dynamics,
hardware safety, or deployment authority.
