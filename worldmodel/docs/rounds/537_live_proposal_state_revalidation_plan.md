# Round 537 live proposal state revalidation: sealed evidence

Status: sealed; preregistered before implementation  
Target ABI: v200

## Objective

Determine whether an ABI v199 body-coordinate proposal is still applicable to a new
ABI v196 physical-state snapshot. Reconstruct the complete proposal-to-source-state
lineage through ABI v198 and ABI v197, compare explicitly selected physical channels
under a sealed validity envelope, and abstain when time or state drift invalidates the
proposal. This is a freshness gate, not a safety or execution gate.

## Mathematical contract

For every declared critical physical channel $i$, let its source interval be
$[l_i^0,u_i^0]$ and its current interval be $[l_i^1,u_i^1]$. With a declared,
dimensioned tolerance $\delta_i\ge 0$, define

$$d_i=\max\left(|l_i^1-l_i^0|,|u_i^1-u_i^0|\right).$$

The proposal is state-current only if $d_i\le\delta_i$ for every critical channel,
both snapshots share the declared unit and physical identity, their clocks agree, and
$0\le t_1-t_0\le\Delta t_{\max}$. A policy may additionally require each current
critical channel to be directly observed rather than prior-persisted.

## Required gates

1. Export a fixed-capacity C17 ABI v200.
2. Require complete ABI v199 materialization, ABI v198 inference, ABI v197 tensor,
   source ABI v196 ingress, and current ABI v196 ingress certificates.
3. Reconstruct exact content lineage: materialization to inference, inference to
   tensor, and tensor to source ingress.
4. Require embodiment, action-space, clock-domain, and declared live-state identities
   to agree at the applicable boundaries.
5. Bind a content-addressed validity policy containing maximum age and a unique,
   complete set of critical typed physical channels.
6. Match channels by entity kind, entity ID, physical quantity, component, and unit;
   never by incidental array position.
7. Evaluate endpoint drift exactly as preregistered, with finite nonnegative tolerances
   and no saturation or unit inference.
8. Distinguish stale-time, state-drift, missing-channel, persisted-evidence, and
   identity-lineage abstentions.
9. Exercise robot and virtual proposals, zero and positive age, unchanged and bounded
   drift, boundary equality, and channel permutation.
10. Reject source/current/provider/tensor/materialization substitution, clock reversal,
    duplicate critical channels, unit mismatch, nonfinite tolerance or state,
    capacity, trailing data, malformed request, and aliasing atomically.
11. Keep controller, policy, hardware, safety, deployment, runtime-active, and
    execution authority false.
12. Pass complete Windows/Linux and independent installed-SDK gates.

## Claim boundary

Passing this round will prove only that a proposal remains within a declared temporal
and state-change envelope relative to its exact source snapshot. It will not prove the
environment is complete, the dynamics model is correct, the action is collision-free,
the controller can track it, the hardware matches, or execution is safe or authorized.

## Sealed verification

- Robot and virtual proposals pass at zero and positive age, at exact drift-boundary
  equality, and with permuted policy-channel declarations.
- Stale time, excessive endpoint drift, missing critical state, required direct
  observation, and embodiment/clock lineage have distinct abstention reasons.
- Optional persisted evidence is accepted only when the sealed policy permits it.
- Provider, tensor, source, current-state, and materialization substitution; reversed
  clocks; duplicate policy channels; unit mismatch; nonfinite tolerance; capacity;
  trailing data; malformed input; and aliasing reject atomically.
- Complete suites pass 217/217 on Windows and 218/218 on Ubuntu 24.04 Linux.
- Independent installed consumers report ABI v200, and all 199 installed public
  headers are byte-identical to source on both platforms.
- Every controller, policy, hardware, safety, deployment, runtime-active, and execution
  authority field remains false.
