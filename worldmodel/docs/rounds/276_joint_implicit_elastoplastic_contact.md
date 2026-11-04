# Round 276 - Joint implicit elastoplastic contact

Date: 2026-08-11

## Result

FAIL, 9/10 gates.

The joint endpoint mechanics pass. The only failure is an evaluation mismatch:
the harness requires exactly zero negative constitutive dissipation, although the
plan declares a `2e-7` certificate tolerance. Measured negative roundoff is only
`8.80e-32`.

## Sealed evidence

- Population presented / certified / safe abstentions: `500 / 498 / 2`.
- Matched sequential penetration / energy failures repaired: `228 / 65`.
- Maximum complementarity / joint residual: `3.64e-15 / 3.64e-15`.
- Maximum penetration: `2.08e-17`.
- Maximum cone / tangency residual: `1.71e-13 / 3.55e-15`.
- Maximum momentum residual: `1.10e-14`.
- Positive combined energy: `0`.
- Energy-identity residual: `2.80e-14`.
- Negative dissipation roundoff: `8.80e-32` (exact-zero gate fails).
- Regimes: `970` separate, `51` zero friction, `214` stick, `298` slip.

## Interpretation

The joint equations repair the composition defect from Round 275. Endpoint
normal complementarity and radial return are simultaneously satisfied, and the
backward-Euler kinetic-plus-stored energy identity holds. Overall acceptance is
withheld because the implemented gate contradicts the declared numerical
tolerance. Round 277 must leave the solver unchanged and evaluate dissipation
against `2e-7`, while preserving this historical failure.

Artifacts:

- `src/joint_implicit_elastoplastic_contact.py`
- `experiments/276_joint_implicit_elastoplastic_contact_harness.py`
- `data/round-276-joint-implicit-elastoplastic-contact.json`
- `docs/rounds/276_joint_implicit_elastoplastic_contact_plan.md`

