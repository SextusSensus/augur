# Round 352 preregistration: observation-driven state reconciliation

## Motivation

Round 351 proves one-step tracking and physical feasibility for every member of a
finite declared disturbance set, but correctly commits no branch because the realized
disturbance is unknown. A usable embodied loop now needs a causal observation boundary:
associate post-step measurements with exactly one prior proposal and advance state
without silently converting a predicted scenario into truth.

ABI v21 certificates alone are insufficient for this task. They contain predicted
joint witnesses and complete physical certificates, but intentionally omit the
hypothetical next contact, mode, actuator-exposure, electrothermal, and source states.
ABI v22 must therefore take the original immutable ABI-v21 request and inputs, replay
each branch deterministically into private fixed-capacity scratch, and compare the
result with a complete timestamped observation transaction.

## Causal contract

One reconciliation request identifies exactly one previously evaluated candidate by
candidate, model, trajectory, and input-evidence identities. Its observation identity
is stable and nonzero. A pre-seal fixture audit exposed that the inherited stack has
two epochs: ABI v20 predicts joint kinematics at $t+\Delta t$, while ABI v19 evaluates
instantaneous contact/resource feasibility and advances its resource state at proposal
time $t$. ABI v22 therefore declares both epochs. Joint observations must match
$t+\Delta t$ and resource observations must match the ABI-v19 proposal timestamp $t$,
each within the preregistered timestamp tolerance. Future, pre-proposal, stale,
duplicate, cross-epoch, or mismatched evidence abstains without state. This does not
claim that ABI-v19 resource state has been propagated to the joint horizon.

The boundary accepts identity-keyed observations for every active joint and every
mutable physical state family produced by the proposal:

- joint position and velocity at the joint horizon epoch;
- compliant contact deformation, tangential elastic/plastic displacement, stored
  energy, and cumulative dissipation;
- contact mode and persistence state;
- actuator peak-exposure state;
- electrothermal winding/case state;
- shared-source bus/SOC state at the proposal/resource epoch.

Missing, duplicate, unknown, wrong-unit, wrong-frame, wrong-time, nonfinite, or
nonmonotone records make the transaction invalid. A partial observation never causes
a partial commit.

## Association mathematics

For scalar observed component $k$ and scenario $s$, define the normalized innovation

$$
r_{s,k}=\frac{|y_k-\hat y_{s,k}|}{\tau_k},\qquad
R_s=\max_k r_{s,k},
$$

where every tolerance $\tau_k$ is positive, finite, unit-bearing, caller-declared,
and part of the evidence identity. Joint predictions come from the ABI-v21 witness;
all mutable resource predictions come from deterministic replay of the unchanged
ABI-v19 transaction into private scratch.

The best scenario minimizes $(R_s,\;\text{scenario_id})$. Association is accepted
only if:

$$
R_{(1)}\le 1
\quad\text{and}\quad
R_{(2)}-R_{(1)}>m,
$$

for a finite nonnegative declared ambiguity margin $m$. With one scenario, only the
first inequality applies. A tie or insufficient margin is explicitly ambiguous and
commits nothing. This is deterministic finite-hypothesis consistency, not Bayesian
inference, likelihood, calibrated confidence, or proof that the selected mechanism
is physically true.

## Correction and commit rule

On unique association, ABI v22 copies the **observed** joint and resource state into
caller-owned next-state buffers, preserving identity, units, frames, timestamps, and
monotone cumulative quantities. Predicted values remain audit witnesses and are never
substituted for missing measurements. All state families commit atomically only after
association and all structural, physical-domain, and monotonicity checks pass.

The resulting snapshot is explicitly multi-epoch. A later time-alignment round is
required before it can be consumed as one simultaneous physical state. ABI v22 does
not relabel proposal-time resource observations as horizon-time measurements.

The certificate records every scenario score, the best and second-best identities and
scores, the limiting observed component, association disposition, and byte-preserved
prior identities. Runtime-active, hardware-approved, and execution-authorized remain
false; successful reconciliation is state bookkeeping, not motion authority.

## ABI-v22 requirements

- at most 16 scenarios, 32 active joints, 8 contacts, 32 actuators, and 16 sources;
- caller-owned output buffers with explicit capacities and no heap allocation;
- deterministic identity joins independent of scenario and observation record order;
- complete output/input overlap rejection and no writes on malformed contracts;
- private replay of every branch using the unchanged ABI-v19 physics path;
- exact timestamp causality and monotone cumulative resource-state validation;
- atomic all-family observed-state commit only after unique association;
- explicit associated, ambiguous, inconsistent, invalid, proposal-only, runtime-false,
  hardware-false, and execution-false fields.

## Sealed gates

1. independent two-scenario normalized-innovation reference;
2. exact reconstruction of hypothetical ABI-v19 resource states for every branch;
3. unique association commits observed joint/contact/mode/exposure/thermal/source state;
4. midpoint tie and insufficient-margin ambiguity commit nothing;
5. outside-all-tolerances inconsistency commits nothing;
6. timestamp, proposal identity, evidence identity, replay identity, and replay-byte
   mismatch fail closed;
7. scenario and every observation-family permutation preserve identity-keyed results;
8. missing/duplicate/unknown/unit/frame/nonfinite/nonmonotone/capacity/alias contracts
   fail without writing any output;
9. branch replay failure, physically infeasible prior branch, and resource-domain
   mismatch cannot associate or commit;
10. byte-deterministic replay, allocation-free warning-clean C17 ABI v22, ABI v1-v21
    package integrity, empirical timing disclosure, and nongranting authority.

## Claim boundary

Passing may establish atomic, explicitly two-epoch state reconciliation against one finite declared
hypothesis set under complete, caller-declared, tolerance-bounded observations and a
deterministic declared model. It cannot establish sensor calibration or authenticity,
optimal estimation, Bayesian posterior correctness, observability beyond the fixture,
continuous uncertainty, outlier robustness, asynchronous fusion, clock
synchronization, time-aligned resource propagation, delayed/out-of-sequence update correctness, mechanism truth,
hardware safety, WCET, deployment, or execution authority.
