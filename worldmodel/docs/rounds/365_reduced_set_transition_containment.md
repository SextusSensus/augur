# Round 365: reduced-set transition containment

## Result

Accepted: **PASS, 10/10 sealed gates**. Canonical evidence is
`data/round-365-reduced-set-transition-containment.json`; package 0.35.0 passes
**38/38** native tests.

## Constructive witness

ABI v35 propagates each predecessor generator through

$$
A(w)=\begin{bmatrix}1&w\\0&1\end{bmatrix}
$$

and represents bounded curvature with
$b(w)=(\frac12w^2,w)^T$. A named generator is matched only when the successor has the
same nonzero ID and exact propagated vector. Unmatched generators are bounded by the
coordinate residual radii

$$
\rho_Q=\sum_i|g_{Qi}|,\qquad \rho_J=\sum_i|g_{Ji}|.
$$

The propagated center must equal the successor center, while explicitly identified
successor Q- and J-axis remainder generators must satisfy
$R_Q\ge\rho_Q$ and $R_J\ge\rho_J$. Fused evidence is withheld unless every transition
is certified, even when the nested physical transaction is otherwise accepted.

## Scientific finding

A strengthened nonzero-radius transaction exposed that generator IDs are semantic:
they identify a shared latent coefficient across cells. Assigning fresh IDs to the
same physical uncertainty makes the preserved portion unmatched, correctly requiring
the successor remainder to cover the full uncertainty. With continuous IDs, the exact
preserved portion matches and only discarded uncertainty consumes remainder budget.

The verifier independently recomputes residuals and exhausts their sign corners.
Exact named transitions, a nondegenerate box-reduced transaction, mutation controls,
hybrid abstention, nested bindings, source permutation, 32 byte replays, allocation
inspection, package metadata, strict C/C++ compilation, and all 38 regressions pass.

## Claim boundary

This is a sufficient interval-residual witness, not an exact general zonotope-inclusion
algorithm. Failure to certify is not proof of disjointness. The result does not prove
minimal successor sets, preservation under arbitrary basis changes, global trajectory
existence, derivative truth, WCET, hardware safety, deployment, or execution authority.
The overall project remains open.
