# Round 605 causal start-time wait/replan decision: sealed progress

Status: sealed on 2026-08-17  
ABI: v250  
Package version: 2.9.0

ABI v250 turns a moving-world rejection into a bounded causal scheduling decision.
For each declared start delay it propagates obstacle centers and uncertainty to the
new start, shortens the remaining prediction horizon, reparameterizes the same
hypothesis lineage, and recomputes ABI v249. Safe schedules are ranked by path score,
wait cost, and inverse-clearance risk under a declared tolerance.

A clear scene selects `EXECUTE_NOW`. The registered crossing blocks immediate motion
but clears later, so the system selects `WAIT_THEN_EXECUTE` with a 1-second delay.
Persistent uncertainty across every schedule selects `REPLAN` and abstains from an
executable proposal.

## Verification

- Strict Windows MSVC `/W4 /WX /permissive-` build passes.
- ABI v250 layout, integration, and invariance tests: 3/3 passed.
- Focused ABI v244--v250 chain: 19/19 passed.
- Execute-now, wait-to-clear, collision, unresolved, no-admissible replan, wait-cost
  monotonicity, duplicate-delay, horizon, identity, and atomic-refusal cases pass.
- Schedule permutation, time-origin translation, nine/17-node path refinement, and
  common rigid-frame rotation preserve the physical choice.
- Delayed hypotheses propagate both nominal center and accumulated uncertainty; they
  do not claim a new future observation.
- Deterministic pointer-independent replay and input immutability pass.
- Isolated installed-package C17 consumer builds and exits successfully.
- All 249 installed public headers are byte-identical to source.
- ABI v250 header SHA-256:
  `CA75C246C0123DFCE1800976A54983267B185B9C1F3E420A75DF3860D96052EB`.
- Package metadata is valid JSON and reports version 2.9.0 and ABI v250.

Score change: causal branching/counterfactual search 60% -> 65% (+0.40 weighted),
persistent environment state 69% -> 70% (+0.10), goal-conditioned planning/policy
95% -> 97% (+0.16), independent safety supervisor 38% -> 40% (+0.10), and end-to-end
benchmarks 75% -> 78% (+0.12). Overall moves from 68.69% to **69.57%** (public
shorthand 70%). Actual training remains 2%; the formal 60% training milestone remains
uncertified.

The decision is a model-relative proposal over declared delays and one prediction
lineage. It does not command waiting or motion, refresh observations, react after
execution begins, prove perception or behavior calibration, certify safety, or
authorize hardware, deployment, runtime, or execution.
