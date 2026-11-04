# Round 213: Coupled Sustained Contact Stack

Result: **PASS**, 11/11 gates.

Source-only free acceleration is combined with a coupled three-contact LCP over
recursive three-body stack rollouts. On 300 held-out episodes, coupled state RMSE
is `3.60e-15`, independent contact projection is `0.3602`, and unprojected free
dynamics is `3.1894`.

All gaps and impulses are nonnegative. Maximum complementarity, discrete total-
momentum, and static support-transmission residuals are `2.20e-16`, `3.00e-15`,
and `6.66e-16`. A static stack is invariant at three step sizes and transmits
the exact weight above each contact. Increasing only top-body force opens the
upper gap from zero to `6.059 m`. Independent projection fails by `0.4239`.

This remains a frictionless analytical three-body stack with a small active-set
solver. It is not evidence for deformation, large sparse contact graphs, sensors,
simulation transfer, control, hardware, or deployment.
