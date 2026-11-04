# Round 606 observation-driven schedule revalidation: sealed progress

Status: sealed on 2026-08-17  
ABI: v251  
Package version: 2.10.0

ABI v251 recomputes an existing ABI v250 proposal, validates a strictly newer ABI
v249 environment epoch, rebuilds the schedule request with the same alternatives and
objective, and compares the fresh semantic decision. The result is `UNCHANGED`,
`REVISED`, or `CANCEL_REPLAN`; old certificates remain immutable.

Consistent fresh evidence preserves execute-now. A newly observed crossing revises
execute-now to a 1-second wait. Persistent uncertainty produces cancel/replan, while
a previously uncertain scene that clears revises replan to execute-now.

## Verification

- Strict Windows MSVC `/W4 /WX /permissive-` build passes.
- ABI v251 layout, integration, and invariance tests: 3/3 passed.
- Focused ABI v244--v251 chain: 22/22 passed.
- Unchanged, newly blocked, cancel/replan, newly clear, stale sequence, same epoch,
  future-dated observation, freshness lag, identity mismatch, and atomic refusal pass.
- Schedule permutation, clock translation, nine/17-node path refinement, and common
  rigid-frame rotation preserve the semantic revision.
- Both the prior v250 chain and updated v249 chain are recomputed; caller verdicts are
  not trusted. Inputs remain immutable and replay is deterministic.
- Isolated installed-package C17 consumer builds and exits successfully.
- All 250 installed public headers are byte-identical to source.
- ABI v251 header SHA-256:
  `C2A8B5BC6140756274643E156108ACFB6E4730C197960223C2E4E3E63A8719FA`.
- Package metadata is valid JSON and reports version 2.10.0 and ABI v251.

Score change: causal branching/counterfactual search 65% -> 68% (+0.24 weighted),
persistent environment state 70% -> 73% (+0.30), goal-conditioned planning/policy
97% -> 98% (+0.08), independent safety supervisor 40% -> 44% (+0.20), and end-to-end
benchmarks 78% -> 81% (+0.12). Overall moves from 69.57% to **70.51%** (public
shorthand 71%). Actual training remains 2%; the formal 60% training milestone remains
uncertified.

This establishes discrete fresh-evidence proposal comparison only. It does not prove
sensor authenticity, perception completeness, automatic command cancellation,
continuous online feedback, safety certification, hardware, deployment, runtime, or
execution authorization.
