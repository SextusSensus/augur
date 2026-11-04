# Round 215 Plan: Sparse Graph Contact Solver

Contact operators are stored in canonical CSR form. Projected SOR uses diagonal
preconditioning and visits only stored nonzeros. Per-sweep work is `O(nnz(A))`,
not `O(m^2)`, for `m` contacts. Branching tree graphs use
`A=h J M^-1 J^T`; cyclic graphs add preregistered compliance `epsilon I` to make
redundant constraints positive definite rather than hiding singularity.

Cross-check one-to-three-contact graphs against exact active sets. Scale bounded-
degree branching and cyclic graphs through 128 contacts. Require projected,
primal, dual, and complementarity residuals at `1e-9`; deterministic replay;
contact-order permutation equivariance; CSR nonzeros at most eight per contact;
useful warm starts; and fail-closed nonconvergence. Compliance is reported in
every result. This does not establish rigid zero-compliance cycles, frictional
cones, real-time latency, simulation, hardware, or deployment authority.
