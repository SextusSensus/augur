# Round 269 - Certificate-defined cone termination

Date: 2026-08-11

## Result

FAIL, 9/10 preregistered gates.

The opt-in rule recovers exactly Round 268 cases `212`, `438`, and `463` from
complete convex certificates despite false optimizer-success flags, and preserves
all 497 historical successes exactly. However, one recovered output has a
`1.39e-7` Coulomb-cone violation, exceeding the independent `2e-8` physical gate.

## Evidence

- Identical graphs accepted by broad certificate: `500/500`.
- Historical successes preserved exactly: `497/497`.
- Recovered historical case IDs: `212, 438, 463`.
- Recovered optimizer-success flags: all false.
- Maximum KKT stationarity / complementarity: `1.58e-6 / 1.17e-6`.
- Maximum cone violation: `1.39e-7` (fails).
- Maximum normal penetration: `1.60e-12`.
- Positive energy: zero.
- Impossible `1e-12` certificate safely abstains with no state.

## Interpretation

KKT and physical tolerances serve different purposes. The broad `2e-6` KKT
certificate can establish proximity to a convex optimum but cannot authorize a
state that misses the tighter Coulomb admissibility gate. A repair must restore
cone feasibility, reconstruct the state, and recompute KKT; changing the physical
gate would erase the evidence rather than solve the problem.

Artifacts:

- `src/certificate_defined_cone_termination.py`
- `experiments/269_certificate_defined_cone_termination_harness.py`
- `data/round-269-certificate-defined-cone-termination.json`
- `docs/rounds/269_certificate_defined_cone_termination_plan.md`

