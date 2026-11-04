# Round 297 preregistration: certified robust feedback reasoning

## Question

Can the accepted scenario-robust physical reasoner be used as a receding-horizon
feedback policy whose selected action carries an explicit, checkable practical-
stability certificate for every declared physical scenario?

## Mathematical contract

For velocity error `e = v - v_target`, use the common Lyapunov function

`V(e) = 0.5 * ||e||^2`.

An action is certified only when every scenario prediction satisfies

`max_s V(e_next_s) <= rho * V(e) + epsilon`, with `0 <= rho < 1` and
`epsilon >= 0`.

Repeated certified steps therefore establish practical convergence toward the
invariant sublevel set `V <= epsilon / (1-rho)`. This is a finite-scenario,
discrete-action certificate, not a claim of global asymptotic stability.

## Frozen evaluation requirements

1. Reject malformed stability parameters and mismatched physical contracts.
2. Certify only actions satisfying the inequality in every declared scenario.
3. Demonstrate closed-loop entry into the predicted invariant set from outside
   it for both low- and high-mass virtual plants.
4. Preserve the inequality at every accepted rollout step.
5. Demonstrate state feedback through action changes as observations change.
6. Preserve scenario/action order invariance and exact replay.
7. Bound and report planner edges and scenario simulations exactly.
8. Abstain when no action can be physically simulated or certified.
9. Leave the input world unchanged.
10. Keep every output proposal-only and incapable of granting execution.

## Scope boundary

Passing establishes practical Lyapunov stability only for the tested velocity
objective, action library, timestep, and declared finite scenarios. It does not
establish continuous-distribution robustness, contact-rich stability, actuator
dynamics, latency robustness, real-time deadlines, or hardware safety.
