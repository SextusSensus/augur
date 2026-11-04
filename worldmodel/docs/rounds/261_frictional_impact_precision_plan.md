# Round 261 Plan: Frictional-Impact Candidate Precision

Round 260 remains 9/10 because golden refinement drifts from an exact symmetric
grid minimizer when objective differences are below floating resolution. Round
261 preregisters a versioned selection layer without modifying Round 260.

Run the Round 260 solve. For every slip, independently reconstruct the best exact
angular-grid candidate and its reduced objective `f_grid`; evaluate the refined
candidate objective `f_refined`. Define

`eta=64 eps max(1,|f_grid|,|f_refined|)`.

Use refinement only if `f_refined < f_grid-eta`; otherwise retain the grid
candidate. Recompute normal impulse, world/body impulses, post-contact velocity,
cone and restitution residuals, and energy from the selected candidate. Record
both objectives, `eta`, and `grid` or `refined` provenance.

Preregister the unchanged Round 260 symmetric and frictionless reductions, the
same 1,000-case supported full-coupling population, physical laws, 100 dense
boundary oracles, nonworsening candidate selection, observation of both grid and
refined selections, frame/pair/world/scaling equivariance, paradox abstention,
replay/refusal/work accounting, and nongranting authority. No simultaneous
multi-contact impact or paradox resolution is claimed.
