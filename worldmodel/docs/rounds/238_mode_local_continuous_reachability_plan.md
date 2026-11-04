# Round 238 Plan: Mode-Local Continuous Reachability

Fix a symmetric positive-definite contact operator `A` and friction vector `mu`.
For one contact-mode assignment `q`, active-set equations have the form

`M_q lambda = R_q d`, hence `lambda = K_q d`, `K_q=M_q^-1 R_q`,

and contact velocity is `w=(A K_q-I)d`. Both are affine in uncertain demand `d`.
For a demand box, exact component extrema of a linear map follow from coefficient
signs; no sampling or corner-sufficiency assumption is needed.

Select the center mode with the bounded active-set solver, then certify its defining
inequalities over the entire demand box with a frozen positive margin: separation
normal velocity; active normal impulse; stick cone slack; or slip tangential-
velocity sign. If every inequality holds, return the exact component impulse hull
and its affine certificate. If any can reach a mode boundary, return no hull.

Require agreement with all explicit demand corners and 20,000 interiors; exact
component extrema; point-box agreement; linear width scaling while mode support is
preserved; nonvacuous certification across one-to-three contacts; tangent
reflection and contact permutation equivariance; mode-boundary abstention;
friction-uncertainty refusal; invalid-input refusal; replay; and nongranting output.

This certifies continuous demand uncertainty only inside a fixed mode region with
fixed `A` and `mu`. It does not certify friction/operator uncertainty, mode-crossing
boxes, persistent dynamics, feedback, hardware, or execution.
