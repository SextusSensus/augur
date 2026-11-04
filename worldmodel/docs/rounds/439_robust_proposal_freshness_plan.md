# Round 439 preregistration: robust proposal freshness binding

## Objective

Bind an ABI v102 unique robust proposal—or its abstention—to an explicitly identified
world-state observation and monotonic clock domain. A proposed candidate remains fresh
only when the observation identity and clock match the declared decision context and
its integer age does not exceed a caller-declared maximum. Stale evidence must abstain.

## Preregistered gates

1. preserve the ABI v102 proposal and bind exact proposal/observation identities;
2. accept exact-boundary age and abstain above it, on clock mismatch, or on an upstream
   abstention;
3. reject time reversal, integer overflow, zero identities, stale proposal content,
   malformed status combinations, hidden data, and aliases atomically;
4. prove deterministic integer-only time semantics without wall-clock reads;
5. expose C17 ABI v103 and installed package metadata;
6. retain no action-selection, policy, runtime, hardware, safety, or execution authority.

## Claim boundary

Passing will establish freshness bookkeeping relative to caller-supplied monotonic time
and observation identities. It will not prove sensor truth, synchronization accuracy,
empirical calibration, controller safety, or permission to command a robot.
