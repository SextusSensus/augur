# Round 259 Plan: Continuous Sphere Collision Event and Impulse

Round 258 derives an impulse at a supplied event. Round 259 preregisters
continuous event detection for two spheres moving with constant world linear
velocities over horizon `h>0`.

Let `r=p_a-p_b`, `v=v_a-v_b`, and `R=r_a+r_b`. Solve the earliest root in
`[0,h]` of

`||r+t v||^2=R^2`.

Use a cancellation-resistant quadratic evaluation. If initially penetrated,
return `abstained_initial_overlap` with no event/impulse because the causal impact
occurred before the interval. Exact initial touching is an event only when normal
relative velocity is negative. Stationary, separating, discriminant-negative, or
out-of-horizon pairs return `no_collision_in_horizon`.

At impact, compute `n=(r+t v)/R` from body `b` toward `a` and
`c=p_a+t v_a-r_a n`, construct event-time positions, and invoke Round 258.
Preregister analytic head-on/tangent/miss/separating cases, 1,000 constructed
impact roots against an independent polynomial oracle, contact-surface residual,
time-shift consistency, pair reversal, world rotation/translation, common length/
velocity scaling, restitution/passivity composition, overlap/no-event no-state
behavior, replay/nonmutation, malformed refusal, and nongranting authority.
General shapes, acceleration within the horizon, broad phase, and friction remain
outside scope.
