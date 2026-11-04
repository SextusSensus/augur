# Round 211: Coupled Multi-Contact Complementarity

Result: **PASS**, 11/11 gates.

A source-only learned restitution-demand model is composed with an exact active-
set LCP solver for four-body chains. On 2,200 cases with disjoint masses and
restitution, coupled velocity RMSE is `7.82e-16`; independent pairwise impulses
reach `0.1599`, and persistence reaches `0.7286`. Pairwise solving produces
maximum complementarity failure `2.724` because shared-body coupling is omitted.

Candidate and active contact counts both cover zero through three. Maximum
momentum and reflection residuals are `1.78e-15` and `4.44e-16`; primal, dual,
complementarity, and energy-creation violations are zero.

This establishes the need for joint constraint solving in multi-contact state
transitions. It remains an analytical frictionless one-dimensional instantaneous
impact system, not sustained/deformable contact, simulation, sensing, control,
hardware, or deployment evidence.
