# Round 249 Plan: Strong-Coupling Convergence Stress Audit

Round 248 demonstrates weakly coupled spatial Coulomb-contact fixed points but
does not establish global convergence or uniqueness. Round 249 changes no solver
logic. It maps that unresolved boundary adversarially.

For block-diagonal local metric `D`, construct

`A = L (I + rho K) L^T`, where `D=L L^T`,

`K` is symmetric, has zero diagonal contact blocks, and is normalized to spectral
norm one. Sweep `rho in {0.05,0.25,0.50,0.75,0.90}`. Since every eigenvalue of
`I+rho K` is at least `1-rho`, every tested operator remains SPD, while `rho`
controls dimensionless cross-contact strength.

Preregister the following gates before execution:

1. every constructed operator is SPD and retains supported local blocks;
2. the `rho=0.05` baseline converges completely;
3. every tested SPD system converges within the fixed iteration budget;
4. zero and three deterministic random initial states reach one impulse;
5. reversing contact order reaches the same unpermuted impulse;
6. an independently iterated under-relaxed Jacobi map agrees when it converges;
7. accepted impulses satisfy normal complementarity, Coulomb disks, passivity,
   and the best-response residual;
8. exact replays are deterministic;
9. deliberate iteration exhaustion exposes no impulse;
10. all outputs remain nongranting.

Use two and four contacts, 40 systems per `(contact_count,rho)` cell, tolerance
`1e-9`, and a 20,000-sweep budget. Multi-start, order, and Jacobi agreement use
`1e-7`; physical residual uses `2e-7`. These thresholds and the population must
not change after seeing results. A failed universal gate is evidence against
claiming general strong-coupling convergence, not permission to narrow the claim.
