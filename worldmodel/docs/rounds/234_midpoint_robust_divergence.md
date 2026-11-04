# Round 234: Midpoint and Robust Safety Divergence

Result: **PASS**, 8/8 gates.

Round 233's failed ablation was a measurement error, not evidence of equivalence.
The gate asked whether the midpoint-selected action was unsafe anywhere in the
uncertainty set, but its counter additionally required the robust selector to
abstain. This excludes cases where robust reasoning finds a different safe action.
Round 233 and its negative evidence remain unchanged.

Let `Theta` be an interval uncertainty set containing its midpoint `theta_bar`.
For trajectory safety predicate `S(theta,F)`, robust safety
`forall theta in Theta: S(theta,F)` necessarily implies `S(theta_bar,F)`. The
converse is false because a single midpoint evaluation does not quantify over
`Theta`.

The frozen constructive case makes the physics explicit. Midpoint planning over
`v=[0.5,1.5] m/s`, `m=[0.3,3] kg`, `mu=[0,0.8]`, ten `0.02 s` steps, and forces
`{-20,0,20} N` selects `-20 N`. At the allowed corner `v0=0.5 m/s`, `m=0.3 kg`,
and `mu=0`, the frictionless closed form gives

`v_10 = 0.5 + 10(0.02)(-20)/0.3 = -12.833333 m/s`,

violating the `2 m/s` limit. The implementation agrees within `3.6e-15`. Robust
reasoning rejects that force and proposes the safe `0 N` alternative, precisely
the case Round 233's conjunction failed to count.

Across 1,000 deterministic interval problems, 570 have a midpoint-safe nominal
trajectory whose selected action is unsafe somewhere in the uncertainty set.
Every robust safety declaration respects the logical implication, and 3,960
sampled executions of robustly selected forces remain within their declared speed
limits. Replay, refusal, and nongranting gates pass.

This establishes a safety-quantifier distinction and a scalar counterexample. It
does not prove corner exactness for arbitrary coupled dynamics, optimal control,
probabilistic risk calibration, real sensor intervals, actuator feasibility,
hardware safety, or execution authority.
