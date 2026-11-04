# Round 236 Plan: Adaptive Multi-Contact Precision

Round 235 exposed two numerical failures separate from its physical refutation of
continuous corner enclosure: one point exhausted a fixed solve budget, and a
finite-hypothesis hull differed by `7.71e-11` under a `2e-12` equality gate.

For a fixed coupled-contact problem, solve over a frozen ladder of decreasing
residual tolerances and increasing iteration budgets. Accept only when two
consecutive converged impulse vectors differ by at most `2e-10` and the finer
projected/complementarity/friction residual is at most `2e-10`. Charge every matrix
term. If the ladder ends first, expose no impulse.

For an explicitly finite hypothesis set, certify every hypothesis independently.
Form a component hull expanded by the maximum declared point-certificate radius.
This is a numerical stability enclosure for the finite set, not a proof of the
unknown exact real-arithmetic solution. Continuous demand/friction boxes remain
uncertified because Round 235 refuted corner sufficiency.

Require point agreement with tight independent mode enumeration for small systems;
recovery beyond deliberately insufficient coarse budgets; finite-hypothesis
containment of stricter reference solves; reflection and permutation equivariance;
deterministic tolerance/budget selection; exact work accounting; no-state refusal;
invalid-policy refusal; and nongranting authority.
