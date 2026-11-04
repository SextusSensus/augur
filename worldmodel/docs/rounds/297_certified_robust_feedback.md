# Round 297: certified robust feedback reasoning

## Result

**FAIL — 8/10 sealed gates. Feedback-stability promotion is withheld.**

The controller admits a common action only if every low/high-mass prediction
satisfies `V_next <= 0.8 V + 0.005`, where
`V = 0.5 ||v-v_target||^2`. Contract rejection, per-action certification,
feedback dependence, exact replay and order invariance, bounded work, physical-
failure abstention, isolation, and nongranting authority pass.

The high-mass virtual plant enters the predicted practical set and remains
certified. The low-mass plant takes one certified positive action and then
abstains. At that state, the zero action has worst-case `V_next = 0.00620348`,
above the certificate bound `0.00600919`. Consequently, recursive feasibility
and the claimed practical-stability rollout are not established.

This is useful negative evidence: an individually valid one-step Lyapunov
condition is insufficient unless the certified action set remains feasible after
the transition. The controller source should be frozen while a revised slack is
tested for robust control invariance on a broader, newly declared state domain.
