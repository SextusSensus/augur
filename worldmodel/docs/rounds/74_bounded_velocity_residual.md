# Round 74: Bounded Velocity Residual

Date: 2026-08-09  
Result: **rejected (9/10 gates passed)**  
Evidence: `data/round-74-bounded-velocity-residual.json`

## Model

Round 74 freezes Round 73 and changes only velocity through
`v_next = v_current + alpha_regime (v_73 - v_current)`. Each observable regime
selects `alpha` from `{0.25, 0.50, 0.75, 1.00}` using source strata. The convex
construction cannot amplify or reverse Round 73's proposed velocity change.

Selected scales are closing `0.75`, overlap `1.00`, and `0.25` for lateral
clear, separating, and separated-nonclosing. Position, impulse, contact,
routing, temporal state, and support remain exactly frozen.

## Results

| Quantity | Calibration improvement by depth 0/1/2 | Unseen improvement by depth 0/1/2 | Gate |
|---|---|---|---|
| Position | 69.29% / 72.52% / 71.51% | 66.31% / 68.42% / 54.32% | pass |
| Velocity | 44.96% / 45.26% / 43.28% | 43.13% / 39.04% / 30.43% | pass |
| Impulse | 50.75% / 47.13% / 42.63% | 58.83% / 48.06% / 29.49% | pass |
| Contact balanced accuracy | 100% / 96.62% / 95.46% | 100% / 91.67% / 91.99% | pass |

Unseen depth-2 velocity RMSE falls from `0.25244 m/s` to `0.20273 m/s`, a
19.69% improvement over Round 73. All ordinary authority thresholds pass.
However, maximum calibration-depth velocity RMSE degradation relative to Round
73 is 23.70%, exceeding the preregistered 5% preservation limit.

## Scientific interpretation

Convex shrinkage repairs unseen velocity authority without touching other
heads, but independent fine-grained source selection does not control aggregate
source-depth degradation. Preservation must become an explicit feasibility
constraint during joint selection.

## Claim boundary

Teacher-forced observable-history transition authority remains unaccepted.
Autonomous recursion, planning, policy, hardware safety, and deployment remain
unproven.

## Identities

- core SHA-256: `e8bbc93797edb1df9b64f8d483ee152abd93efb4eb910367cd2502afdde6fff4`;
- checkpoint SHA-256: `58500521f72758ced84daa033f46260653332b987342e9cf49bf8fe5b21cbef5`;
- evidence SHA-256: `dbb6f452da8f4aafda967c7484ba701bcb09e56c6d5db767cae2d4b2c1bfa9e1`.

## Next falsifiable step

Jointly select the finite regime-scale vector while enforcing the 5% source
depth degradation constraint, leaving the interpolation test untouched.
