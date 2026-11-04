# Round 351: finite-scenario robust contact tracking

## Result

Accepted: **PASS, 10/10 sealed gates**. Canonical evidence is
`data/round-351-finite-scenario-robust-contact-tracking.json`.

## Model and certificate

ABI v21 evaluates a caller-declared finite set of additive joint-acceleration
disturbances. For each scenario $s$ and active joint $j$ it computes

$$
\ddot q_{j,s}=\ddot q^*_j+k_{p,j}(q^*_j-q_j)
  +k_{d,j}(\dot q^*_j-\dot q_j)+d_{j,s},
$$

checks the same one-step discrete Lyapunov contraction and rate limits as ABI v20,
then sends that scenario's candidate acceleration through the unchanged ABI-v19
contact-through-resource transaction. Robust feasibility means every enumerated
scenario passes both tracking and physical feasibility. The limiting scenario is the
maximum contraction residual, with the smallest stable scenario ID breaking ties.

## Evidence

The independent scalar reference matches both signed disturbances, predicted state,
Lyapunov value, and contraction residual. A one-joint pair remains tracking-feasible
but correctly fails physical robustness because opposite accelerations cannot both
balance the fixed support. A two-joint balanced construction passes both scenarios:
the internal joint efforts are approximately $-10^{-4}$ and $+10^{-4}$ N m, with
floating balance residual $4.69\times10^{-10}$.

Every scenario preserves the exact compliant-contact force as the derived contact
wrench and the prescribed physical contact load. Scenario and joint-record order do
not change identity-keyed results; equal residuals select the smallest scenario ID.
Contraction, acceleration, solver, actuator, thermal, and source blockers all make
the robust proposal false.

Malformed scenario identity, duplicate joint identity, units, nonfinite values,
unknown joints, empty/over-capacity sets, time, state ABI, state finiteness, active-
body cardinality, and top-level or nested output aliases fail before writing. The
430,032-byte fixed-capacity certificate is byte-identical over 32 replays. The source
contains no heap-allocation calls, the warning-clean C17 consumer passes, and all
24 native ABI tests pass. Sampled timing is characterization only, not WCET.

## State and authority

No scenario branch commits joint, contact, actuator-exposure, thermal, or source
state because the actual disturbance has not been observed. Proposal-only is true;
runtime-active, hardware-approved, and execution-authorized remain false.

## Claim boundary

This establishes one-step all-scenario tracking and complete physical feasibility
only for the finite, explicitly enumerated acceleration-disturbance set and declared
models. It does not establish continuous-set or probabilistic robustness, calibrated
uncertainty, delay robustness, recursive feasibility, realized state, actuator-servo
behavior, global or continuous-time stability, WCET, hardware safety, deployment, or
execution authority. The overall research project remains incomplete.
