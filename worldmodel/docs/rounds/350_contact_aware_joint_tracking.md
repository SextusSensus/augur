# Round 350: contact-aware joint tracking

## Result

Accepted: **PASS, 15/15 sealed gates**. Canonical evidence is
`data/round-350-contact-aware-joint-tracking.json`.

## Controller and certificate

ABI v20 adds a fixed-capacity computed-acceleration proposal above ABI v19. For each
active joint it joins measured state, target, body, actuator, and downstream results
by identity; computes

$$
\ddot q_d=\ddot q^*+k_p(q^*-q)+k_d(\dot q^*-\dot q);
$$

predicts one zero-order-hold constant-acceleration step; and checks the declared
quadratic tracking witness

$$
V^+\le\rho V+\epsilon.
$$

Only after that tracking check does it redirect a local candidate dynamics-state
array through the unchanged ABI-v19 pipeline. The exact ABI-v18 contact force remains
the ABI-v14 prescribed support wrench and ABI-v9 external body load used by ABI v15.
Predicted joint state and contact, mode, actuator-exposure, electrothermal, and source
state commit together only when both tracking and complete physical feasibility pass.

## Evidence

The independent scalar reference matches acceleration, constant-acceleration
kinematics, and both Lyapunov values to numerical precision. The basic strict witness
drops from `2.5e-6` to `5.0e-7`. Two active joints remain identity-exact when targets,
dynamics states, actuator models/states, and thermal records are reversed. A global
SE(3) coordinate change preserves joint-space decisions and body-frame loads.

A physically supported nonzero proposal uses a revolute $y$ axis and contact center
of pressure $x=0.008/98.1$ m. Its `0.08 rad/s^2` proposal produces `0.016 N*m`
loaded joint effort while prescribed-contact balance remains below `1e-7`. The same
proposal with a centered point contact satisfies the tracking inequality but fails
physical moment balance and atomically rolls every state family back.

The finite-horizon declared plant moves its support center of pressure to balance the
computed inertial moment. Eight consecutive steps commit with strictly decreasing
$V$; the ninth predicted step increases $V$, is detected at the tracking stage, and
does not commit. This negative boundary is part of the accepted evidence: Round 350
does not claim convergence beyond the certified horizon.

Acceleration saturation, explicit contraction failure, compliant-solver exhaustion,
unsupported contact moment, actuator limit, thermal limit, and source limit all
produce noncommitting outcomes. Invalid unit, identity, time, nonfinite, capacity,
and alias contracts fail before writing. ABI v20 is allocation-free and deterministic;
its request/input/target/joint-result/certificate/summary sizes are
`80 / 40 / 88 / 120 / 26,872 / 128` bytes. The warning-clean C17 consumer and all
23 native ABI tests pass. Sampled timings are empirical, not WCET.

## Claim boundary

This establishes one-step and eight-step finite-horizon contraction for the declared
discrete articulated/contact model while every committed proposal passes the native
contact-through-resource transaction. It does not establish state-estimation truth,
unmodeled-dynamics or delay robustness, actuator-servo realization, continuous-time
or global stability, recursive feasibility for arbitrary references, WCET, hardware
safety, deployment, or authority. Proposal-only remains true; runtime, hardware, and
execution flags remain false. The overall project remains incomplete.
