# Round 238: Mode-Local Continuous Reachability

Result: **PASS**, 10/10 gates.

For fixed positive-definite contact operator `A`, fixed friction `mu`, and one
certified Coulomb mode `q`, active-set equations are linear:

`M_q lambda = R_q d`, so `lambda=K_q d`, `K_q=M_q^-1 R_q`.

Contact velocity is likewise `w=(A K_q-I)d`. The implementation bounds each
component exactly over a continuous demand box using coefficient signs, then
checks the mode-defining normal, friction-cone, and tangential-velocity inequalities
over that entire box. A certificate is exposed only when every inequality retains
a positive `1e-8` support margin; otherwise it abstains with no impulse hull.

All 200 evaluation boxes through three contacts certify after 204 generation
attempts. Affine hulls match the component extrema of all 5,564 explicit corner
states within `3.33e-16` and contain every one of 20,000 independent interiors.
Zero-width error is `2.84e-16`. For 198 paired boxes that remain in the same mode,
doubling demand width doubles impulse-hull width within `2.22e-16`. The minimum
certified physical mode margin is `1.011e-4`, well above the frozen threshold.

Tangential reflection and contact permutation errors are zero. Boundary-crossing
boxes return no hull, friction intervals are rejected, invalid operators fail,
replay is deterministic, and all certificates remain nongranting.

This is an exact component reachable hull for continuous **demand** uncertainty
inside fixed contact modes. It does not certify friction or operator uncertainty,
mode-crossing boxes, correlations outside the declared demand box, persistent
dynamics, feedback, real-time operation, hardware safety, or execution authority.
