# Round 298: corrected robust feedback evidence

## Result

**FAIL — 8/10 sealed gates. Scalar-slack correction is rejected.**

The Round 297 controller source was frozen and its negative result preserved.
Increasing practical slack from `0.005` to `0.0055` was evaluated on five new
x-velocity errors, two actual masses, and 20 requested feedback steps each.
Only 43 of 200 decisions were feasible. Recursive-feasibility and invariant-set
gates fail; all admitted actions still satisfy the robust Lyapunov inequality.

The failure localizes a conceptual mismatch. Candidate wrenches regulate only
the x direction, while `V = 0.5 ||v-v_target||^2` penalizes x, y, and z.
Gravity and contact evolve the unactuated z component, so the controller can
abstain even at zero x error. A larger scalar slack would obscure this mismatch.

The next correction must define a symmetric positive-semidefinite task metric
`P` and certify `V = 0.5 e^T P e` on the controlled subspace. Unregulated
directions remain subject to the underlying physical solver and safety bounds;
they must not be silently claimed as stabilized.
