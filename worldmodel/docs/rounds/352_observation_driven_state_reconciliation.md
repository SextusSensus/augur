# Round 352: observation-driven state reconciliation

## Result

Accepted: **PASS, 10/10 sealed gates**. Canonical evidence is
`data/round-352-observation-driven-state-reconciliation.json`.

## Reconciliation model

ABI v22 binds a complete measured-state transaction to one prior ABI-v21 finite-
scenario proposal. It first recomputes ABI v21 and requires the supplied 430,032-byte
certificate to match byte-for-byte. It then reconstructs each hypothetical branch by
replaying its joint acceleration through the unchanged ABI-v19 physical transaction.

For observed component $k$ and scenario $s$, association uses

$$
R_s=\max_k\frac{|y_k-\hat y_{s,k}|}{\tau_k}.
$$

The best score must not exceed one, and its separation from the second-best score must
strictly exceed the declared ambiguity margin. Stable scenario identity breaks score
ties for reporting, but a tie is never accepted as a unique association.

## Two explicit epochs

Pre-seal verification exposed an inherited timing distinction: ABI v20 predicts joint
position and velocity at $t+\Delta t$, while ABI v19 advances contact/resource state
at proposal time $t$. ABI v22 therefore preserves two explicit timestamps:

- joint observations: $t+\Delta t$;
- contact, mode, exposure, thermal, and source observations: $t$.

The committed record is explicitly multi-epoch and is not claimed to be one
simultaneous physical snapshot. Relabeling resource state as horizon-time state would
have been scientifically false; time-aligned resource propagation remains open.

## Evidence

Independent normalized-innovation calculations match both scenarios. Exact synthetic
observations reconstruct and select scenario IDs 10 and 20 respectively with score
zero. A midpoint produces equal scores and abstains as ambiguous; a distinct best
score also abstains when it does not clear the declared margin. Observations outside
every tolerance are inconsistent and commit nothing.

A unique association atomically copies measured joint, contact, mode, actuator-
exposure, electrothermal, and source state. No predicted value substitutes for missing
measurement. Scenario and observation-family record permutations preserve identity-
keyed scores and selected scenarios.

Timestamp, identity, altered prior certificate, missing/duplicate records, unit,
nonfinite, monotonicity, capacity, top-level alias, and deeply nested alias contracts
fail before writing. Solver, actuator, thermal, and source replay failures also commit
nothing. Thirty-two full output replays are byte-identical. The implementation is
fixed-capacity and allocation-free; the warning-clean C17 consumer and all 25 native
ABI tests pass. Timing samples are empirical characterization, not WCET.

## Authority and claim boundary

Successful reconciliation updates caller-owned bookkeeping state but grants no motion
authority. Proposal-only remains true; runtime-active, hardware-approved, and
execution-authorized remain false.

This establishes atomic, explicitly two-epoch state reconciliation against a finite
declared hypothesis set under complete tolerance-bounded observations and declared
models. It does not establish sensor calibration/authenticity, probabilistic or
optimal estimation, general observability, continuous uncertainty, asynchronous
fusion, clock synchronization, time-aligned resource propagation, delayed/out-of-
sequence correctness, mechanism truth, WCET, hardware safety, deployment, or
execution authority. The overall project remains incomplete.
