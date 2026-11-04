# Round 266 - Budgeted polynomial-work passive impact

Date: 2026-08-11

## Result

PASS, 10/10 preregistered gates.

Round 265's exact active-set reference requires `2^m` candidate modes. This round
replaces that backend with deterministic projected Gauss-Seidel over the contact
mobility's CSR representation. Work is explicitly budgeted in stored matrix terms.
The public contract returns either a fully certified transition or no impulse and
no post-state.

## Sealed evidence

- Exact-reference comparison graphs: `300`, through eight contacts.
- Maximum generalized post-velocity disagreement: `9.84e-10`.
- Maximum compression certificate residual: `1.61e-9`.
- Maximum final penetration velocity: `3.28e-10`.
- Maximum energy-identity residual: `1.62e-9`.
- Maximum positive kinetic-energy change: `0`.
- Active sparse chains: `16 / 32 / 64` contacts.
- Chain matrix terms used: `39,560 / 307,474 / 2,505,530`.
- Deliberately insufficient budget: safe `abstained_solver_budget`.
- Gates: `10/10`.

The active 64-contact chain would require enumerating `2^64` exact active sets.
The iterative backend instead stores 190 nonzero mobility terms and converges in
13,187 sweeps under the fixed 30-million-term budget.

## Numerical lesson

An initial large-chain diagnostic at projected tolerance `1e-10` was correctly
refused: its local projected residual accumulated to a `3.54e-6` graph-wide
compression-work error. Tightening the internal optimization tolerance to `1e-13`
reduced the 64-contact energy-identity residual below `1.5e-9`. The physical
certificate was not relaxed. This demonstrates why an optimizer stopping rule
alone is not an adequate mechanics certificate.

## Claim boundary

Demonstrated: deterministic, budget-accounted, certified simultaneous frictionless
normal impact that agrees with the accepted exact reference on small graphs and
reaches active sparse chains through 64 contacts.

Not demonstrated: a worst-case polynomial iteration bound, large dense contact
graphs, simultaneous friction, collision discovery, persistent contacts, learned
perception, hardware safety, or execution authority.

Artifacts:

- `src/budgeted_passive_impact.py`
- `experiments/266_budgeted_passive_impact_harness.py`
- `data/round-266-budgeted-passive-impact.json`
- `docs/rounds/266_budgeted_passive_impact_plan.md`

