# Round 261: Frictional-Impact Candidate Precision

Result: **FAIL**, 9/10 gates.

The tie-aware versioned solver repairs Round 260's physical regression. The
symmetric impulse error falls from `7.07e-9` to `2.22e-16`; frictionless reduction,
1,000 full-coupling cases, restitution, Coulomb feasibility, passivity, 100 dense
oracles, candidate nonworsening, symmetries, scaling, paradox abstention, work
accounting, refusal, and nongranting gates pass.

The selection-path coverage gate fails. All random-population slips choose
`refined`, while the deliberately symmetric regression chooses `grid`; the
harness collected path coverage only from the random population and therefore
reports `not_applicable, refined`. At the regression, grid and refined objectives
both display `-0.8640000000000001`, the selection tolerance is `1.42e-14`, and
the correct grid branch is used. The solver repair works, but the preregistered
population-coverage gate remains false.

A new evaluation must include deliberately tied cases in the branch-coverage
population. Round 261 remains negative. Simultaneous multi-contact impact,
paradox resolution, hardware, and execution authority remain unsupported.
