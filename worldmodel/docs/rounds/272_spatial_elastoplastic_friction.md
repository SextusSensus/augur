# Round 272 - Spatial elastoplastic friction

Date: 2026-08-11

## Result

PASS, 10/10 preregistered gates.

Transported tangent memory now produces a constitutive traction. A radial return
map retains elastic displacement inside radius `mu N/k` and converts overflow to
irreversible plastic slip. The body traction is `-k e`, so stick is Hookean and
slip saturates the supplied Coulomb force bound `mu N`.

The discrete balance uses stored energy `U=0.5 k||e||^2`; absorbed contact work
minus stored-energy increase is nonnegative. Force pairs and body-frame moments
are equal and opposite. The output is explicitly a constitutive force, never an
impact impulse or execution command.

## Sealed evidence

- Gates / random populations: `10/10 / 500`.
- Regimes: `511` separate, `179` zero friction, `247` stick, `1,394` slip.
- Minimum dissipation: `-0.0`.
- Maximum energy-balance residual: `0`.
- Cone / tangency residuals: `3.55e-15 / 1.55e-14`.
- Internal linear / torque residuals: `4.44e-15 / 6.39e-14`.
- Rotating-normal transport error: `1.08e-18`.
- Partition elastic / plastic errors: `1.39e-17 / 5.55e-17`.
- Contact/body permutation errors: `0`; world error: `1.78e-15`.

## Claim boundary

Demonstrated: a passive 3D elastoplastic Coulomb constitutive response driven by
stable contact memory, supplied material increments, geometry, stiffness, friction,
and normal forces.

Not demonstrated: solving normal force, integrating body velocity or pose,
damping/rate dependence, identifying material parameters or contact identity,
hardware safety, or execution authority.

Artifacts:

- `src/spatial_elastoplastic_friction.py`
- `experiments/272_spatial_elastoplastic_friction_harness.py`
- `data/round-272-spatial-elastoplastic-friction.json`
- `docs/rounds/272_spatial_elastoplastic_friction_plan.md`

