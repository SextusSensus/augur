# Round 214 Plan: Sparse Projected Contact Solver

For tridiagonal contact matrix `A`, projected SOR updates one impulse at a time:

`lambda_i <- max(0, lambda_i + omega((b_i-sigma_i)/A_ii-lambda_i))`,

where `sigma_i` contains only the two neighboring contacts. One sweep therefore
uses `3n-2` matrix terms and `O(n)` memory. Convergence requires projected
residual `||lambda-max(0,lambda-D^-1(A lambda-b))||_inf <= 1e-10`, plus primal,
dual, and complementarity checks.

Cross-check all small cases against exact active-set enumeration. For static and
dynamic chains of 8, 16, 32, 64, and 128 contacts, require convergence, exact
weight transmission in static stacks, nonnegative gaps/impulses, deterministic
replay, and linear per-sweep term counts. A deliberately insufficient iteration
budget must fail closed. Iteration count need not be linear; only each sparse
sweep is claimed linear. No runtime or hardware authority follows.
