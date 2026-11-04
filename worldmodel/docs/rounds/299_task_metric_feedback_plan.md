# Round 299 preregistration: task-metric robust feedback

## Correction

Replace the Euclidean full-velocity Lyapunov function with

`V(e) = 0.5 * sum_b e_b^T P_b e_b`,

where every task metric `P_b` must be finite, symmetric, positive semidefinite,
nonzero, and supported by the declared force-action span. For the present x-only
velocity task, freeze `P = diag(1,0,0)`. Report full unregulated velocity but do
not include it in, or make stability claims from, the task certificate.

Restore the original `rho=0.8`, `epsilon=0.005` contract. Evaluate the same five
x-error states from Round 298 on low/high actual masses for 20 feedback steps,
with both scenarios retained in each decision.

## Acceptance gates

1. Reject nonsymmetric, indefinite, zero, nonfinite, and action-span-incompatible
   metrics.
2. Preserve Rounds 297-298 as negative evidence and record the new source hash.
3. Keep all 200 decisions recursively feasible.
4. Satisfy the task-metric Lyapunov inequality for every admitted scenario.
5. Enter and preserve `V <= 0.025` for every rollout.
6. Use state-dependent positive, zero, and negative actions across the lattice.
7. Preserve scenario/action order and exact replay.
8. Preserve exact 5-edge/10-scenario-simulation work per step and explicit
   physical-failure abstention.
9. Preserve source-world isolation.
10. Keep all outputs nongranting and proposal-only.

Passing would establish only finite-lattice practical stability of the declared
x task. It would not establish stability of y/z motion, arbitrary tasks, global
states, continuous uncertainty, contacts outside the fixture, actuator dynamics,
latency, real-time execution, or hardware authority.
