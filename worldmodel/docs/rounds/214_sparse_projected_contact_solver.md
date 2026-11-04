# Round 214: Sparse Projected Contact Solver

Result: **PASS**, 10/10 gates.

Projected SOR matches exact active-set solutions across 900 one-to-three-contact
systems with maximum impulse error `7.07e-10`. Static and dynamic chains converge
at 8, 16, 32, 64, and 128 contacts. At 128 contacts, one sweep uses exactly
`382 = 3n-2` matrix terms; dynamic solving takes 208 sweeps and static weight
transmission takes 7,705. Maximum dynamic constraint residual is `3.54e-12` and
maximum static support error is `7.54e-8`.

Replay is deterministic and an insufficient iteration budget fails closed. The
claim is linear memory and work per sweep, not linear iteration count or runtime.
The solver remains tridiagonal, frictionless, analytical, and unqualified for
real-time, arbitrary graphs, simulation, hardware, or deployment.
