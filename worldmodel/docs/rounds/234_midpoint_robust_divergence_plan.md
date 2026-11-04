# Round 234 Plan: Midpoint and Robust Safety Divergence

Round 233's gate name asks whether the midpoint-selected force is unsafe anywhere
in the declared uncertainty set. Its implementation instead counts

`midpoint_unsafe AND robust_selector_abstained`.

Those propositions are not equivalent: a robust selector may reject the unsafe
midpoint force and propose a different safe force. Preserve Round 233 unchanged
and audit this mismatch in a new round.

For parameters `theta=(v,m,mu)`, constant force `F`, horizon `N`, and scalar
Coulomb transition `T`, define midpoint safety as

`max_k |T_k(mid(theta),F)| <= L`

and robust safety as

`sup_theta max_k |T_k(theta,F)| <= L`.

Midpoint evaluation is one member of the uncertainty set, so robust safety implies
midpoint safety; the converse need not hold. Use the frozen Round 233 case as a
constructive counterexample and verify its frictionless corner analytically:
`v_N=v_0+N h F/m` when `mu=0`.

Require exact reproduction of the predicate decomposition; analytical agreement
at the frictionless corner; unsafe midpoint action with a safe robust alternative;
the one-way safety implication over a broad deterministic population; sampled
interior agreement with robust safety declarations; deterministic replay; invalid
input refusal; and nongranting authority. This audit changes neither Round 233's
code nor evidence.
