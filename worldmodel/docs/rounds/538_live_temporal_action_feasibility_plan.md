# Round 538 live temporal action feasibility: sealed evidence

Status: sealed; preregistered before implementation  
Target ABI: v201

## Objective

Determine whether a state-current ABI v199 body-coordinate action proposal is
reachable from a content-addressed prior command reference under explicit per-channel
slew limits. Bind the decision to the ABI v200 revalidation certificate, its exact
ABI v199 materialization, one clock domain, and one embodiment/action space.

## Mathematical contract

For channel $i$, prior reference $p_i$, proposed value $q_i$, elapsed clock ticks
$\Delta k=k_1-k_0$, declared seconds per tick $\tau>0$, and maximum slew
$r_i\ge0$, define

$$T=\Delta k\tau,\qquad e_i=|q_i-p_i|,\qquad b_i=r_iT.$$

The proposal is temporally feasible exactly when $e_i\le b_i$ for every action
channel. At zero elapsed ticks only unchanged commands are feasible. Arithmetic must
remain finite; units, channel identities, action kinds, and the channel set must match
exactly, independent of declaration order.

## Required gates

1. Export a fixed-capacity C17 ABI v201.
2. Require a complete ABI v199 materialization and current ABI v200 revalidation.
3. Verify both input content identities and their exact mutual lineage.
4. Bind a content-addressed prior-command reference and content-addressed policy.
5. Require clock, embodiment, action-space, target-schema, channel, kind, and unit
   agreement; match channels by identity rather than array position.
6. Detect reversed time and overflow before subtraction or multiplication.
7. Distinguish missing reference, stale reference, lineage, and slew abstentions.
8. Test robot and virtual actions, zero/positive time, equality boundary, permutation,
   malformed identities, duplicates, units, nonfinite values, capacity, and aliasing.
9. Keep controller, limiter, policy, hardware, safety, deployment, runtime, and
   execution authority false.
10. Pass complete Windows/Linux and independently installed SDK verification.

## Claim boundary

Passing proves only conformance to a declared first-order command slew envelope. It
does not prove actuator dynamics, acceleration/jerk feasibility, collision avoidance,
stability, controller tracking, transmission or achievement of the prior command,
hardware compatibility, or safe/authorized execution.

## Sealed verification

- Robot and virtual proposals pass at positive time, exact slew-boundary equality,
  zero-time equality, and under permuted policy declaration order.
- Missing reference channels, stale references, lineage faults, and excessive slew
  abstain distinctly; malformed inputs reject atomically.
- Complete suites pass 219/219 on Windows and 220/220 on Ubuntu 24.04 Linux.
- Independent installed consumers report ABI v201; all 200 installed public headers
  are byte-identical to source on both platforms.
- Every authority field remains false.
