# Round 270 - Radially polished cone certificate

Date: 2026-08-11

## Result

PASS, 10/10 preregistered gates.

For optimizer-unsuccessful candidates only, the complete tangent vector is
uniformly contracted toward zero until every Coulomb disk is satisfied, then all
constraints, multipliers, KKT residuals, velocities, impulses, and energy are
recomputed. Earlier default behavior remains unchanged.

## Sealed evidence

- Identical graphs certified: `500/500`.
- Unchanged optimizer-success outputs: `497/497`, bitwise.
- Radially polished historical cases: `212, 438, 463`.
- Maximum polishing objective cost: `1.17e-6`.
- Strict improvements over Round 267: `435`.
- Random feasible oracles: `5,000`; improvements over solution: `0`.
- Maximum cone violation: `1.88e-8`.
- Maximum normal penetration: `1.60e-12`.
- Maximum KKT stationarity / complementarity: `1.58e-6 / 1.93e-7`.
- Maximum energy-identity residual: `1.12e-13`.
- Maximum positive energy change: `0`.

The maximum cone residual now comes from an unchanged optimizer-success output;
all three polished cases have zero measured cone violation.

## Claim boundary

Accepted: staged product-cone maximum dissipation after passive normal impact for
small supplied graphs through eight contacts, including independent tangent
directions, coupled normal feasibility, fail-closed certification, and explicit
radial repair of numerically marginal candidates.

Not demonstrated: joint normal/tangent impulse optimization, persistent contact
and stick/slip memory, scalable large friction graphs, autonomous collision
geometry, hardware safety, or execution authority.

Artifacts:

- `src/radially_polished_cone_certificate.py`
- `experiments/270_radially_polished_cone_certificate_harness.py`
- `data/round-270-radially-polished-cone-certificate.json`
- `docs/rounds/270_radially_polished_cone_certificate_plan.md`

