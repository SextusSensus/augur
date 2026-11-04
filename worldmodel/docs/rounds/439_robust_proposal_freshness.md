# Round 439 result: robust proposal freshness binding

## Result

PASS. ABI v103 binds an ABI v102 proposal receipt to caller-declared episode, state,
observation, clock-domain, and monotonic integer-time identities. It performs no system
clock read.

For observation time \(t_o\), evaluation time \(t_e\), and maximum age \(H\), the
proposal is current only when

\[
t_e\ge t_o,\qquad t_e-t_o\le H,
\]

the observation clock matches the proposal's physical clock domain, and ABI v102
actually proposed a unique candidate. Equality at \(H\) is accepted. A larger age,
clock mismatch, or upstream abstention yields an explicit abstention with no candidate
in the summary. Time reversal and addition overflow are malformed inputs and reject
atomically.

## Verified gates

- zero-age and exact-horizon cases remain current;
- stale, clock-mismatched, and upstream-abstaining cases abstain;
- proposal, state, observation, and provenance identities are content-bound;
- time reversal, integer overflow, zero identifiers, stale proposal content, malformed
  status combinations, reserved data, and aliases reject without changing outputs;
- repeated calls are byte-identical and all time fields are integers;
- deterministic C17 ABI v103, package 1.3.0 metadata, and 106/106 native tests.

## Claim boundary

Freshness is relative only to caller-supplied identities and monotonic ticks. It does
not prove that a sensor observation is truthful, that clocks are physically
synchronized, that the world has not changed, or that the candidate is safe to execute.
Selection, ranking, policy, runtime, hardware, safety, and execution authority remain
false.

Evidence: `data/round-439-robust-proposal-freshness.json`.

