# Round 215: Sparse Graph Contact Solver

Result: **PASS**, 10/10 gates.

CSR projected SOR agrees with 750 exact small active-set solutions within
`6.96e-10`. Branching and compliant cyclic graphs converge at 8–128 contacts.
The 128-contact tree stores 508 nonzeros and takes 1,510 iterations; the cyclic
grid stores 792 nonzeros (`6.19/contact`) and takes 21,692. Maximum combined
constraint residual is `2.59e-9`. Contact-order permutation error is `2.46e-10`.
A warm start reduces a representative solve from 1,093 to 768 iterations.

Cyclic tests explicitly add compliance `1e-5`; rigid redundant cycles are not
claimed unique. Storage and per-sweep work are sparse-linear, but iteration count
is not real-time bounded. Friction, ill-conditioned arbitrary graphs, simulation,
hardware, and deployment remain unproven.
