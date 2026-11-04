# Round 236: Adaptive Multi-Contact Precision

Result: **FAIL**, 8/10 gates.

Consecutive-solution refinement certifies 179 of 180 independently mode-enumerated
coupled-contact cases. Maximum error among certified cases is `1.7773e-11`; one
case exposes no impulse because the ladder does not obtain the required consecutive
certificate. Selected tolerances are `1e-10` for 54 cases and `1e-12` for 125,
showing that refinement is materially used.

The fixed-budget recovery gate also fails: all 80 coarse solves are deliberately
limited to one iteration and abstain, but adaptive refinement certifies only 60,
below the preregistered minimum of 70. The remaining cases remain no-state rather
than leaking an uncertified impulse. Thus increasing iteration budgets alone does
not guarantee consecutive-solution certification across arbitrary coupled modes.

The finite-hypothesis repair succeeds. All 120 hypotheses certify, and a hull
expanded by the declared `2e-10` numerical radius contains every independent
`1e-13`-tolerance reference solve. Minimum reference-to-bound margin is
`1.9991e-10`; cumulative work is 242,048 matrix terms. This repairs Round 235's
finite numerical semantics without changing its failed `2e-12` historical gate.

Reflection error is zero, permutation error `3.64e-13`, replay and work accounting
are exact, malformed policies refuse, and exhausted precision returns no impulse.
All certificates are nongranting and `continuous_box_certified=false`.

This is an empirical consecutive-solution numerical certificate. It is not a
real-arithmetic error theorem, a complete solver for arbitrary conditioning, a
continuous-box reachable set, real-time evidence, feedback control, hardware
safety, or execution authority.
