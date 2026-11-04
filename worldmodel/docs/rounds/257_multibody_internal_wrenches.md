# Round 257: Multi-Body Internal Wrench Pairs

Result: **PASS**, 10/10 gates.

Pairwise point impulses now compose multiple accepted free-body transitions
atomically. Each interaction applies equal-and-opposite world impulses and the
corresponding body-frame moment arms. The output audits every pair, accumulated
per-body wrenches, total internal linear impulse, total world torque impulse, and
summed child work. Any child abstention exposes no body population.

Across 200 random populations through six bodies, maximum pairwise wrench
residual is `2.00e-15`, total linear impulse is `2.22e-16`, total torque impulse
is `4.00e-15`, linear-momentum drift is `3.55e-15`, and summed energy-identity
residual is `9.81e-14`. Central, isolated, pair-reversal, point-shift, body and
interaction permutation, replay, refusal, and nongranting gates pass.

Interaction impulses remain supplied evidence. Constraint and collision impulse
discovery, articulated joints, learned action selection, hardware safety, and
execution authority remain unsupported.
