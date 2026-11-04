# Round 300: robust CLF-CBF feedback

## Result

**PASS — 10/10 sealed gates. Declared linear-barrier filtering is accepted.**

The task-space Lyapunov condition is now composed with a discrete position
barrier `h(p)=b-Ap`. Every proposed action must satisfy both
`V_next <= rho V + epsilon` and
`h_next >= (1-alpha)h` in every declared mass scenario.

In the near-wall intervention fixture, unconstrained task feedback selects
`force_+20`, while the joint CLF-CBF layer rejects it and selects `force_+10`.
Across three initial x velocities, two actual masses, and 20 steps, all 120
decisions remain jointly feasible and safe. The smallest realized wall margin is
`0.0159134759`. Each decision uses exactly five shared edges and ten scenario
simulations.

Malformed barriers reject. Initially unsafe inputs and forced physical failures
abstain explicitly. Scenario/action order, replay, source-world isolation, and
nongranting authority pass.

This establishes invariance only for the declared linear wall and finite virtual
fixtures. It does not establish arbitrary-geometry collision avoidance, global
recursive feasibility, delay or actuator robustness, continuous uncertainty,
real-time performance, hardware safety, or execution authority.
