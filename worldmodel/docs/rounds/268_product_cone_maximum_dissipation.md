# Round 268 - Product-cone maximum dissipation

Date: 2026-08-11

## Result

FAIL, 9/10 preregistered gates.

The convex mechanics formulation passes every physical, energetic, optimality,
comparison, symmetry, and authority gate for 497/500 graphs. Acceptance is
withheld because the preregistered gate requires a certified solver-success result
on all 500 graphs, and three cases safely abstain.

## Formulation

The tangent coordinates solve

`min g^T x + 0.5 x^T W x`

over the product of independent Coulomb disks and all coupled post-normal
half-spaces. The feasible set is convex and contains zero. Feasible KKT points
therefore represent global maximum dissipation for the staged tangent problem.

## Sealed evidence

- Random graphs / certified graphs: `500 / 497`.
- Gates: `9/10`.
- Strict improvements over Round 267: `432`.
- Maximum objective improvement over Round 267: `12.7362`.
- Independent random feasible comparisons: `5,000`; improvements over solver: `0`.
- Maximum KKT stationarity / complementarity: `1.58e-6 / 1.93e-7`.
- Maximum cone violation among outputs: `1.88e-8`.
- Maximum normal penetration: `1.60e-12`.
- Maximum energy-identity residual: `1.12e-13`.
- Maximum positive energy change: `0`.

## Failure diagnosis

Cases `212`, `438`, and `463` abstain after SLSQP reports unsuccessful
termination. Their feasibility violations are only `2.06e-9`, `9.35e-9`, and
`1.16e-8`; KKT stationarity remains between `9.54e-9` and `1.27e-7`, and KKT
complementarity between `1.73e-8` and `1.17e-6`. The solver correctly exposes no
partial state. The next repair must restore strict numerical feasibility and then
repeat optimization/certification; this historical gate must not be relaxed.

## Claim boundary

The evidence strongly supports the convex product-cone formulation but does not
accept it as a total implementation because all-graph certified termination
failed. Joint normal/tangent optimization, persistence, scale, hardware, and
authority also remain unclaimed.

Artifacts:

- `src/product_cone_maximum_dissipation.py`
- `experiments/268_product_cone_maximum_dissipation_harness.py`
- `data/round-268-product-cone-maximum-dissipation.json`
- `docs/rounds/268_product_cone_maximum_dissipation_plan.md`

