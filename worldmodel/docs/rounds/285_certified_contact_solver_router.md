# Round 285: certified contact-solver router

## Result

**PASS — 10/10 sealed gates. Deterministic routing accepted for simulation.**

## Routing contract

- 1–3 contacts: bounded and non-enumerative cross-check; both must certify and
  agree within `2e-6`.
- 4–5 contacts: bounded solver first, with non-enumerative fallback on safe
  abstention or an explicit bounded-mode resource cap.
- More than 5 contacts: non-enumerative solver directly.
- Disagreement or unavailable required evidence returns no state.

Every result names the selected and attempted solvers, routing branch,
comparison residual where applicable, and inherited physical certificates.

## Evidence

- Cross-check branch: `60/60`; maximum disagreement `4.75e-7`.
- Bounded-primary branch: `40/40`.
- Resource-triggered scalable fallback: `20/20`.
- Large route: `5/5` at 8, 12, 16, and 24 contacts.
- Positive energy / negative dissipation: `0 / 0`.
- Gap / cone / momentum / identity:
  `8.01e-16 / 5.34e-12 / 1.92e-15 / 6.95e-8`.
- Router-level contact-permutation error: `3.88e-8`.
- Ten forced cross-check disagreements and ten forced large-solver failures all
  returned no state.

## Boundary

Thresholds are accepted defaults, not universally optimal. The router is a
simulation reasoning component with no hardware authority, real-time guarantee,
sensor interface, or learned state-estimation contract.
