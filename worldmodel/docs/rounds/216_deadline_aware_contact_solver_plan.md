# Round 216 Plan: Deadline-Aware Contact Solver

A platform-independent operation deadline is expressed as a maximum number of
stored matrix terms. For `z=nnz(A)` and budget `B`, the solver may execute at
most `floor(B/z)` projected sweeps. It returns impulses only when projected
residual meets `1e-10`; otherwise it returns `abstained_solver_budget`, the final
residual, and no partial state.

Select SOR relaxation from a frozen candidate set using calibration graphs only,
then evaluate disjoint graph seeds/sizes. Require easy cases to converge under a
bounded budget, hard cases to abstain without impulses, larger budgets to recover
the same hard case, all accepted LCP residuals below `1e-8`, exact term accounting,
deterministic results, warm-start compatibility, invalid policy refusal, and
nongranting authority. Wall time is diagnostic only because host scheduling is
not deterministic.
